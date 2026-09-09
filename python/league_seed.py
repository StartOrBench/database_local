import pandas as pd
import psycopg
from pathlib import Path
from dotenv import load_dotenv
import os
from db import connect
import logging

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

# info the user enters...translate to workflow
sleeper_id = 996141837163364352
espn_league_id = 886531664
espn_user_id = '9F8BC138-E98F-4126-8BC1-38E98FC126DF'
sob_username = 'fakeuser'  # created by nfl_seed.seed_users

LEAGUE_COLS = ('external_id', 'provider', 'commissioner_id', 'season', 'league_name', 'visibility',
               'join_policy', 'roster_size', 'num_teams', 'current_week', 'league_rules', 'draft_id')
TEAM_COLS = ('league_id', 'user_id', 'provider_team_id', 'tot_points', 'wins', 'losses',
             'team_name', 'owner_name')
ROSTER_COLS = ('roster_id', 'player_id', 'def_id', 'is_starter')


def copy_stage(cur, table: str, cols: tuple[str, ...], csv_text: str) -> tuple[str, str]:
    """COPY into a temp clone of `table` so the caller can merge instead of inserting blind.

    Seeding has to survive a re-run: a straight COPY of rows that are already
    there dies on the unique constraint and rolls the whole batch back.
    `as select ... with no data` copies the column types but not the identity
    column or the constraints, which is what makes the staging table loadable.
    """
    stage = f'_stage_{table}'
    collist = ', '.join(cols)
    cur.execute(f'drop table if exists {stage}')
    cur.execute(f'create temp table {stage} as select {collist} from {table} with no data')
    with cur.copy(f'copy {stage} ({collist}) from stdin with csv header') as copy:
        copy.write(csv_text)
    return stage, collist


def seed_sleeper_leagues(cur: psycopg.Connection, conn: psycopg.Connection):
    try:
        # hit Sleeper's API and get all their league info
        df = pd.read_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv')
        leagues = df['external_id'].tolist()

        with open(CSV_DIR / 'sleeper/SleeperUserLeagues.csv') as f:
            stage, collist = copy_stage(cur, 'fantasy_leagues', LEAGUE_COLS, f.read())
        cur.execute(f'''insert into fantasy_leagues ({collist}) select {collist} from {stage}
                        on conflict (provider, external_id, season) do nothing''')
        cur.execute(f'drop table {stage}')

        query = 'SELECT COUNT(*) FROM fantasy_leagues'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded fantasy_leagues with {count} records')
        conn.commit()

        # get sob user id
        query = "select user_id from users where username=(%s)"
        cur.execute(query, (sob_username,))
        sob_userid = cur.fetchone()[0]

        for league in leagues:
            try:
                query = "select league_id from fantasy_leagues where external_id=(%s)"
                cur.execute(query, (league,))
                sob_league_id = cur.fetchone()[0]

                teaminfo = pd.read_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(league) + 'TeamInfo.csv'))
                teaminfo = teaminfo.rename(columns={'fpts': 'tot_points', 'display_name': 'owner_name'})
                teaminfo = teaminfo.rename(columns={'provider_user_id': 'user_id'})
                teaminfo['user_id'] = teaminfo['user_id'].astype('object').where(teaminfo['user_id'] == sleeper_id, pd.NA)
                teaminfo.loc[teaminfo['user_id'].notna(), 'user_id'] = sob_userid
                teaminfo.insert(0, 'external_id', sob_league_id)
                teaminfo = teaminfo[['external_id', 'user_id', 'provider_team_id', 'tot_points', 'wins', 'losses', 'team_name', 'owner_name']]

            except FileNotFoundError:
                continue

            stage, collist = copy_stage(cur, 'fantasy_team_info', TEAM_COLS,
                                        teaminfo.to_csv(index=False))
            cur.execute(f'''insert into fantasy_team_info ({collist}) select {collist} from {stage}
                            on conflict (league_id, provider_team_id) do nothing''')
            cur.execute(f'drop table {stage}')

        query = 'SELECT COUNT(*) FROM fantasy_team_info'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded fantasy_team_info with {count} records')
        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding sleeper teams, table fantasy_team_info: {e}')
        conn.rollback()
        raise e
def seed_sleeper_rosters(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    #hit Sleeper's API and get all their league info
    df = pd.read_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv')
    leagues = df['external_id'].tolist()

    # get sob user id
    query = "select user_id from users where username=(%s)"
    cur.execute(query, (sob_username,))
    userid = cur.fetchone()[0]

    try:
        for league in leagues:
            query = "select league_id from fantasy_leagues where external_id=(%s)"
            cur.execute(query, (league,))
            sob_league_id = cur.fetchone()[0]

            user_teamid_query = "select user_team_id, provider_team_id from fantasy_team_info where league_id=(%s)"
            cur.execute(user_teamid_query, (sob_league_id,))
            try:
                team_id = cur.fetchall()
            except TypeError:
                continue

            try:
                df = pd.read_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(league) + 'Rosters.csv'))
            except FileNotFoundError:
                continue

            player_ids = df['player_id']
            numeric_mask = pd.to_numeric(player_ids, errors='coerce').notna()
            player_ids = player_ids[numeric_mask]

            player_ids_list = player_ids.tolist()
            # drop the defenses here, they get merged in on team_abbr further down
            rosters = df.loc[numeric_mask, ['provider_user_id', 'external_id', 'provider_team_id', 'player_id', 'is_starter']].copy()
            rosters['player_id'] = rosters['player_id'].astype('int64')

            query = """
                SELECT l.player_id, l.sleeper_id FROM nfl_player_id_link l
                INNER JOIN nfl_player_info p ON l.player_id = p.player_id
                WHERE l.sleeper_id = ANY(%s)
            """
            cur.execute(query, (player_ids_list,))
            link_ids = cur.fetchall()

            link_ids = pd.DataFrame(link_ids, columns=['player_id', 'sleeper_id'])
            rosters = rosters.rename(columns={'player_id': 'sleeper_id'})
            rosters = pd.merge(rosters, link_ids, on='sleeper_id')

            query = ("""select user_team_id, external_id, provider_team_id from fantasy_team_info
                     join fantasy_leagues on fantasy_team_info.league_id = fantasy_leagues.league_id where external_id=(%s)""")
            cur.execute(query, (league,))
            teams = pd.DataFrame(cur.fetchall(), columns=['user_team_id', 'external_id', 'provider_team_id'])

            rosters = pd.merge(rosters, teams, on=['external_id', 'provider_team_id'])

            def_mask = ~df['player_id'].apply(lambda x: str(x).isdigit())
            def_keys = df.loc[def_mask, ['external_id', 'provider_team_id', 'provider_user_id', 'player_id', 'is_starter']].rename(columns={'player_id': 'team_abbr'})

            query = 'SELECT * FROM nfl_defenses'
            cur.execute(query)
            def_ids = cur.fetchall()

            def_ids = pd.DataFrame(def_ids, columns=['def_id', 'team_abbr'])
            def_link = pd.merge(def_ids, def_keys, on='team_abbr')
            def_link = pd.merge(def_link, teams, on=['external_id', 'provider_team_id'])
            def_link.rename(columns={'user_team_id': 'roster_id'}, inplace=True)

            rosters = rosters.rename(columns={'user_team_id': 'roster_id'})

            # defenses are additional roster rows, not extra columns on the player rows
            rosters['def_id'] = pd.NA
            def_link['player_id'] = pd.NA

            roster_cols = ['roster_id', 'player_id', 'def_id', 'is_starter']
            rosters = pd.concat([rosters[roster_cols], def_link[roster_cols]], ignore_index=True)

            stage, collist = copy_stage(cur, 'fantasy_rosters', ROSTER_COLS,
                                        rosters.to_csv(index=False))
            cur.execute(f'delete from fantasy_rosters where roster_id in '
                        f'(select distinct roster_id from {stage})')
            cur.execute(f'insert into fantasy_rosters ({collist}) select {collist} from {stage}')
            cur.execute(f'drop table {stage}')

        query = 'SELECT COUNT(*) FROM fantasy_rosters'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded fantasy_rosters with {count} records')
        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding sleeper rosters, table fantasy_rosters: {e}')
        conn.rollback()
        raise e

def seed_espn_league(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        with open(CSV_DIR / f'espn/league{espn_league_id}LeagueInfo.csv') as file:
            stage, collist = copy_stage(cur, 'fantasy_leagues', LEAGUE_COLS, file.read())
        cur.execute(f'''insert into fantasy_leagues ({collist}) select {collist} from {stage}
                        on conflict (provider, external_id, season) do nothing''')
        cur.execute(f'drop table {stage}')
        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding espn fantasy league info, table fantasy_leagues: {e}')
        conn.rollback()
        raise e

    try:
        df = pd.read_csv(CSV_DIR / f'espn/league{espn_league_id}TeamInfo.csv')

        query = '''
                select league_id, external_id from fantasy_leagues where external_id=(%s)
                '''
        cur.execute(query, (espn_league_id,))
        sob_league_id = pd.DataFrame(cur.fetchall(), columns=['league_id', 'external_id'])

        query = "select user_id from users where username=(%s)"
        cur.execute(query, (sob_username,))
        sob_userid = cur.fetchone()[0]

        df = pd.merge(df, sob_league_id, on=['external_id'])
        df['provider_user_id'] = df['provider_user_id'].astype('object').where(df['provider_user_id'] == espn_user_id, pd.NA)
        df.loc[df['provider_user_id'].notna(), 'provider_user_id'] = sob_userid
        df = df.rename(columns={'provider_user_id': 'user_id'})
        df = df[['league_id', 'user_id', 'provider_team_id', 'tot_points', 'wins', 'losses', 'team_name', 'owner_name']]

        stage, collist = copy_stage(cur, 'fantasy_team_info', TEAM_COLS, df.to_csv(index=False))
        cur.execute(f'''insert into fantasy_team_info ({collist}) select {collist} from {stage}
                        on conflict (league_id, provider_team_id) do nothing''')
        cur.execute(f'drop table {stage}')
        conn.commit()

        logger.info('espn seeded to fantasy_leagues and fantasy_team_info')

    except Exception as e:
        logger.error(f'Error seeding espn fantasy team info, table fantasy_team_info: {e}')
        conn.rollback()
        raise e
def seed_espn_rosters(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        query = '''
                select user_team_id, provider_team_id from fantasy_team_info
                join fantasy_leagues on fantasy_leagues.league_id = fantasy_team_info.league_id
                    where external_id = (%s)
                '''
        cur.execute(query, (espn_league_id,))
        teams = pd.DataFrame(cur.fetchall(), columns=['user_team_id', 'provider_team_id'])

        df = pd.read_csv(CSV_DIR / f'espn/league{espn_league_id}RosterInfo.csv')

        numeric_mask = pd.to_numeric(df['player_id'], errors='coerce').notna()

        # drop the defenses here, they get merged in on team_abbr further down
        rosters = df.loc[numeric_mask, ['provider_team_id', 'player_id', 'is_starter']].copy()
        rosters['player_id'] = rosters['player_id'].astype('int64')
        player_ids_list = rosters['player_id'].tolist()

        query = """
            SELECT l.player_id, l.espn_id FROM nfl_player_id_link l
            INNER JOIN nfl_player_info p ON l.player_id = p.player_id
            WHERE l.espn_id = ANY(%s)
        """
        cur.execute(query, (player_ids_list,))
        link_ids = pd.DataFrame(cur.fetchall(), columns=['player_id', 'espn_id'])

        rosters = rosters.rename(columns={'player_id': 'espn_id'})
        rosters = pd.merge(rosters, link_ids, on='espn_id')
        rosters = pd.merge(rosters, teams, on='provider_team_id')

        def_keys = df.loc[~numeric_mask, ['provider_team_id', 'player_id', 'is_starter']].rename(columns={'player_id': 'team_abbr'})

        query = 'SELECT * FROM nfl_defenses'
        cur.execute(query)
        def_ids = pd.DataFrame(cur.fetchall(), columns=['def_id', 'team_abbr'])

        def_link = pd.merge(def_ids, def_keys, on='team_abbr')
        def_link = pd.merge(def_link, teams, on='provider_team_id')
        def_link.rename(columns={'user_team_id': 'roster_id'}, inplace=True)

        rosters = rosters.rename(columns={'user_team_id': 'roster_id'})

        # defenses are additional roster rows, not extra columns on the player rows
        rosters['def_id'] = pd.NA
        def_link['player_id'] = pd.NA

        roster_cols = ['roster_id', 'player_id', 'def_id', 'is_starter']
        rosters = pd.concat([rosters[roster_cols], def_link[roster_cols]], ignore_index=True)

        stage, collist = copy_stage(cur, 'fantasy_rosters', ROSTER_COLS,
                                    rosters.to_csv(index=False))
        cur.execute(f'delete from fantasy_rosters where roster_id in '
                    f'(select distinct roster_id from {stage})')
        cur.execute(f'insert into fantasy_rosters ({collist}) select {collist} from {stage}')
        cur.execute(f'drop table {stage}')

        query = 'SELECT COUNT(*) FROM fantasy_rosters'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded fantasy_rosters with {count} records')
        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding espn rosters, table fantasy_rosters: {e}')
        conn.rollback()
        raise e

def main():
    conn = connect()
    cur = conn.cursor()
    seed_sleeper_leagues(cur, conn)
    seed_sleeper_rosters(cur, conn)
    seed_espn_league(cur, conn)
    seed_espn_rosters(cur, conn)
    cur.close()
    conn.close()

if __name__ == '__main__':
    main()