import pandas as pd
import psycopg
from pathlib import Path
from dotenv import load_dotenv
import os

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
sob_username = 'fakeuser'

def seed_sleeper_leagues(cur: psycopg.Connection, conn: psycopg.Connection):
    try:
        # hit Sleeper's API and get all their league info
        df = pd.read_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv')
        leagues = df['provider_league_id'].tolist()

        query = '''
                            COPY fantasy_leagues (
                                provider, provider_league_id, season, league_name, roster_size, num_teams, join_policy, visibility, commissioner_team_name, current_week, roster_preset, scoring_preset, draft_id
                            )
                            FROM STDIN WITH CSV HEADER
                            '''
        with open(CSV_DIR / 'sleeper/SleeperUserLeagues.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM fantasy_leagues'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_leagues with {count} records')
        conn.commit()

        # get sob user id
        query = "select user_id from users where username=(%s)"
        cur.execute(query, (sob_username,))
        sob_userid = cur.fetchone()[0]

        for league in leagues:
            try:
                query = "select league_id from fantasy_leagues where provider_league_id=(%s)"
                cur.execute(query, (league,))
                sob_league_id = cur.fetchone()[0]

                teaminfo = pd.read_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(league) + 'TeamInfo.csv'))
                teaminfo = teaminfo.rename(columns={'fpts': 'tot_points', 'display_name': 'owner_name'})
                teaminfo = teaminfo.rename(columns={'provider_user_id': 'user_id'})
                teaminfo['user_id'] = teaminfo['user_id'].astype('object').where(teaminfo['user_id'] == sleeper_id, pd.NA)
                teaminfo.loc[teaminfo['user_id'].notna(), 'user_id'] = sob_userid
                teaminfo.insert(0, 'provider_league_id', sob_league_id)
                teaminfo = teaminfo[['provider_league_id', 'user_id', 'provider_team_id', 'tot_points', 'wins', 'losses', 'team_name', 'owner_name']]

            except FileNotFoundError:
                continue

            query = '''
                            COPY fantasy_team_info (
                            league_id, user_id, provider_team_id, tot_points, wins, losses, team_name, owner_name
                            )
                            FROM STDIN WITH CSV HEADER
                            '''
            with cur.copy(query) as copy:
                copy.write(teaminfo.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM fantasy_team_info'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_team_info with {count} records')
        conn.commit()

    except Exception as e:
        print(f'Error seeding sleeper teams, table fantasy_team_info: {e}')
        conn.rollback()
        raise e
def seed_sleeper_rosters(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    #hit Sleeper's API and get all their league info
    df = pd.read_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv')
    leagues = df['provider_league_id'].tolist()

    # get sob user id
    query = "select user_id from users where username=(%s)"
    cur.execute(query, (sob_username,))
    userid = cur.fetchone()[0]

    try:
        for league in leagues:
            query = "select league_id from fantasy_leagues where provider_league_id=(%s)"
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
            rosters = df.loc[numeric_mask, ['provider_user_id', 'provider_league_id', 'provider_team_id', 'player_id', 'is_starter']].copy()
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

            query = ("""select user_team_id, provider_league_id, provider_team_id from fantasy_team_info
                     join fantasy_leagues on fantasy_team_info.league_id = fantasy_leagues.league_id where provider_league_id=(%s)""")
            cur.execute(query, (league,))
            teams = pd.DataFrame(cur.fetchall(), columns=['user_team_id', 'provider_league_id', 'provider_team_id'])

            rosters = pd.merge(rosters, teams, on=['provider_league_id', 'provider_team_id'])

            def_mask = ~df['player_id'].apply(lambda x: str(x).isdigit())
            def_keys = df.loc[def_mask, ['provider_league_id', 'provider_team_id', 'provider_user_id', 'player_id', 'is_starter']].rename(columns={'player_id': 'team_abbr'})

            query = 'SELECT * FROM nfl_defenses'
            cur.execute(query)
            def_ids = cur.fetchall()

            def_ids = pd.DataFrame(def_ids, columns=['def_id', 'team_abbr'])
            def_link = pd.merge(def_ids, def_keys, on='team_abbr')
            def_link = pd.merge(def_link, teams, on=['provider_league_id', 'provider_team_id'])
            def_link.rename(columns={'user_team_id': 'roster_id'}, inplace=True)

            rosters = rosters.rename(columns={'user_team_id': 'roster_id'})

            # defenses are additional roster rows, not extra columns on the player rows
            rosters['def_id'] = pd.NA
            def_link['player_id'] = pd.NA

            roster_cols = ['roster_id', 'player_id', 'def_id', 'is_starter']
            rosters = pd.concat([rosters[roster_cols], def_link[roster_cols]], ignore_index=True)

            query = '''
                            COPY fantasy_rosters (roster_id, player_id, def_id, is_starter)
                            FROM STDIN WITH CSV HEADER    
                            '''

            with cur.copy(query) as copy:
                copy.write(rosters.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM fantasy_rosters'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_rosters with {count} records')
        conn.commit()

    except Exception as e:
        print(f'Error seeding sleeper rosters, table fantasy_rosters: {e}')
        conn.rollback()
        raise e

def seed_espn_league(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        query = '''
        
                copy fantasy_leagues (provider, provider_league_id, season, league_name, roster_size, num_teams, join_policy, visibility, commissioner_team_name, current_week, roster_preset, scoring_preset, draft_id)
                from stdin with csv header
                '''
        with open(CSV_DIR / f'espn/league{espn_league_id}LeagueInfo.csv') as file:
            with cur.copy(query) as copy:
                copy.write(file.read())
        conn.commit()

    except Exception as e:
        print(f'Error seeding espn fantasy league info, table fantasy_leagues: {e}')
        conn.rollback()
        raise e

    try:
        df = pd.read_csv(CSV_DIR / f'espn/league{espn_league_id}TeamInfo.csv')

        query = '''
                select league_id, provider_league_id from fantasy_leagues where provider_league_id=(%s)
                '''
        cur.execute(query, (espn_league_id,))
        sob_league_id = pd.DataFrame(cur.fetchall(), columns=['league_id', 'provider_league_id'])

        query = "select user_id from users where username=(%s)"
        cur.execute(query, (sob_username,))
        sob_userid = cur.fetchone()[0]

        df = pd.merge(df, sob_league_id, on=['provider_league_id'])
        df['provider_user_id'] = df['provider_user_id'].astype('object').where(df['provider_user_id'] == espn_user_id, pd.NA)
        df.loc[df['provider_user_id'].notna(), 'provider_user_id'] = sob_userid
        df = df.rename(columns={'provider_user_id': 'user_id'})
        df = df[['league_id', 'user_id', 'provider_team_id', 'tot_points', 'wins', 'losses', 'team_name', 'owner_name']]

        query = '''
                copy fantasy_team_info (league_id, user_id, provider_team_id, tot_points, wins, losses, team_name, owner_name)
                from stdin with csv header
                '''
        with cur.copy(query) as copy:
            copy.write(df.to_csv(index=False))
        conn.commit()

        print('espn seeded to fantasy_leagues and fantasy_team_info')

    except Exception as e:
        print(f'Error seeding espn fantasy team info, table fantasy_team_info: {e}')
        conn.rollback()
        raise e
def seed_espn_rosters(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        query = '''
                select user_team_id, provider_team_id from fantasy_team_info
                join fantasy_leagues on fantasy_leagues.league_id = fantasy_team_info.league_id
                    where provider_league_id = (%s)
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

        query = '''
                        COPY fantasy_rosters (roster_id, player_id, def_id, is_starter)
                        FROM STDIN WITH CSV HEADER    
                        '''
        with cur.copy(query) as copy:
            copy.write(rosters.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM fantasy_rosters'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_rosters with {count} records')
        conn.commit()

    except Exception as e:
        print(f'Error seeding espn rosters, table fantasy_rosters: {e}')
        conn.rollback()
        raise e

def connect(dbname: str) -> psycopg.Connection:
    try:
        return psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=dbname,
        )
    except Exception as e:
        print(f'Error connecting to database {dbname}: {e}')
        raise

def main():
    conn = connect(TARGET_DB)
    cur = conn.cursor()
    seed_sleeper_leagues(cur, conn)
    seed_sleeper_rosters(cur, conn)
    seed_espn_league(cur, conn)
    seed_espn_rosters(cur, conn)
    cur.close()
    conn.close()

if __name__ == '__main__':
    main()