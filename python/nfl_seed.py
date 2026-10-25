from pathlib import Path
import pandas as pd
import os
import psycopg
from db import connect
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

#Assumes DB exists locally!

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'
TEAM_CODES = {'LA': 'LAR', 'WSH': 'WAS'}

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

# ------
# IMPLEMENTATION
# ------

def normalize_team_codes(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Renames source team codes to our team_key in the given columns."""
    return df.assign(**{col: df[col].replace(TEAM_CODES) for col in columns})

def seed_db(cur: psycopg.Connection.cursor, conn: psycopg.Connection) -> None:
    seed_nflteams(cur, conn)
    seed_playerids(cur, conn)
    seed_nflplayers(cur, conn)
    seed_users(cur, conn) #queries for user creation/login here
    seed_player_stats(cur, conn)
    seed_projections(cur, conn)
    seed_team_stats(cur, conn)
    seed_scoreboard(cur, conn)

def seed_nflteams(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        # Check if nfl_teams table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_team_info')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_team_info table does not exist. Run schema files first.')

        # Seed nfl_teams
        query = '''
            COPY nfl_team_info (
                team_key,city,nickname,full_name,conference,
                division,bye_week,head_coach,off_coord,def_coord,
                st_coord,off_scheme,def_scheme,color1,color2,color3,
                color4,logo_url,wordmark_url
            )
            FROM STDIN WITH CSV HEADER
            '''
        with open(CSV_DIR / 'nfl/AllTeams.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM nfl_team_info'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_team_info with {count} records')

        df = pd.read_csv(CSV_DIR / 'nfl/AllTeams.csv')
        df = df['team_key'].rename('team_abbr')

        query = 'copy nfl_defenses (team_abbr) from stdin with csv header'

        with cur.copy(query) as copy:
            copy.write(df.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_defenses'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_defenses with {count} records')

    except Exception as e:
        logger.error(f'Error seeding nfl_teams or nfl_defenses: {e}')
        conn.rollback()
        raise e

def seed_playerids(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_player_id_link')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_player_id_link table does not exist. Run schema files first.')

        query = '''
        COPY nfl_player_id_link (
            mfl_id,sportradar_id,fantasypros_id,gsis_id,pff_id,sleeper_id,
            nfl_id,espn_id,yahoo_id,cbs_id,pfr_id,cfbref_id,rotowire_id,rotoworld_id,
            stats_id,fantasy_data_id
            )
            FROM STDIN WITH CSV HEADER
        '''

        with open(CSV_DIR / 'nfl/playerids.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM nfl_player_id_link'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_player_id_link with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_player_id_link: {e}')
        conn.rollback()
        raise e

def seed_nflplayers(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        # Check if nfl_players table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_player_info')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_player_info table does not exist. Run schema files first.')

        query = 'select player_id, fantasy_data_id from nfl_player_id_link'
        cur.execute(query)
        ids = cur.fetchall()
        ids = pd.DataFrame(ids, columns=['player_id', 'fantasy_data_id'])
        ids = ids.set_index('fantasy_data_id')

        player_info = pd.read_csv(CSV_DIR / 'nfl/AllPlayers.csv', dtype={
            'number': 'Int64', 'weight': 'Int64', 'experience': 'Int64',
            'draft_year': 'Int64', 'draft_round': 'Int64', 'draft_pick': 'Int64',
        })
        player_info = player_info.set_index('sportsdataio_id')

        players_info = pd.merge(player_info, ids, right_index=True, left_index=True)
        players_info = players_info[['player_id', 'team_key', 'number','first_name','last_name','full_name','position','pos_category',
                                     'active','status','height','weight','birthdate','experience','headshot','college_name','draft_year',
                                     'draft_round','draft_pick','draft_team']]

        query = '''
                copy nfl_player_info (
                player_id,team_key,number,first_name,last_name,full_name,position,pos_category,active,
                status,height,weight,birthdate,experience,headshot_url,college,draft_yr,draft_rd,
                draft_pick,draft_team
                )
                FROM STDIN WITH CSV HEADER
                '''

        with cur.copy(query) as copy:
            copy.write(players_info.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_player_info'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_player_info with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_player_info: {e}')
        conn.rollback()
        raise e

def seed_users(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        # Check if users table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='users')")
        if not cur.fetchone()[0]:
            raise Exception('users table does not exist. Run schema files first.')

        query = "insert into users (email, first_name, last_name, username, password) values ('fake@email.com', 'fake', 'user', 'fakeuser', '1234')"
        cur.execute(query)

        query = 'SELECT COUNT(*) FROM users'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded users with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding users: {e}')
        conn.rollback()
        raise e

def seed_player_stats(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_player_weekly_stats')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_player_weekly_stats table does not exist. Run schema files first.')

        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_player_seasonal_stats')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_player_seasonal_stats table does not exist. Run schema files first.')

        query = 'select player_id, gsis_id from nfl_player_id_link'
        cur.execute(query)
        ids = pd.DataFrame(cur.fetchall(), columns=['player_id', 'gsis_id'])

        weekly_stats = pd.read_csv(CSV_DIR / 'nfl/player_weekly_stats.csv', low_memory=False).rename(columns={'player_id': 'gsis_id'})
        season_stats = pd.read_csv(CSV_DIR / 'nfl/player_seasonal_stats.csv').rename(columns={'player_id': 'gsis_id'})
        weekly_stats = normalize_team_codes(weekly_stats, ['team', 'opponent_team'])
        season_stats = normalize_team_codes(season_stats, ['team'])

        weekly_stats = ids.merge(weekly_stats, on='gsis_id').drop(columns='gsis_id')
        season_stats = ids.merge(season_stats, on='gsis_id').drop(columns='gsis_id')

        query = 'select player_id from nfl_player_info'
        cur.execute(query)
        player_ids = pd.DataFrame(cur.fetchall(), columns=['player_id'])

        weekly_stats = player_ids.merge(weekly_stats, on='player_id')
        season_stats = player_ids.merge(season_stats, on='player_id')

        weekly_query = '''
        COPY nfl_player_weekly_stats (
            player_id,season,week,season_type,team,opponent_team,completions,attempts,passing_yards,passing_tds,passing_interceptions,
            sacks_suffered,sack_yards_lost,sack_fumbles,sack_fumbles_lost,passing_air_yards,passing_yards_after_catch,passing_first_downs,
            passing_epa,passing_cpoe,passing_2pt_conversions,pacr,passing_10,passing_16,passing_20,passing_40,carries,rushing_yards,rushing_tds,
            rushing_fumbles,rushing_fumbles_lost,rushing_first_downs,rushing_epa,rushing_2pt_conversions,rushing_10,rushing_12,rushing_20,
            rushing_40,receptions,targets,receiving_yards,receiving_tds,receiving_fumbles,receiving_fumbles_lost,receiving_air_yards,
            receiving_yards_after_catch,receiving_first_downs,receiving_epa,receiving_2pt_conversions,receiving_10,receiving_16,receiving_20,
            receiving_40,racr,target_share,air_yards_share,wopr,special_teams_tds,def_tackles_solo,def_tackles_with_assist,def_tackle_assists,
            def_tackles_for_loss,def_tackles_for_loss_yards,def_fumbles_forced,def_sacks,def_sack_yards,def_qb_hits,def_interceptions,
            def_interception_yards,def_pass_defended,def_tds,def_fumbles,def_safeties,def_punt_blocks,def_pat_blocks,def_fg_blocks,def_2pt_atts,def_2pt_made,misc_yards,fumble_recovery_own,fumble_recovery_yards_own,
            fumble_recovery_opp,fumble_recovery_yards_opp,fumble_recovery_tds,penalties,penalty_yards,fumbles_forced_by_opp,fumbles_not_forced,
            fumbles_out_of_bounds,fumbles_total,fumbles_lost_total,punt_returns,punt_return_yards,
            kickoff_returns,kickoff_return_yards,fg_made,fg_att,fg_missed,fg_blocked,fg_long,fg_pct,fg_made_0_19,fg_made_20_29,
            fg_made_30_39,fg_made_40_49,fg_made_50_59,fg_made_60_,fg_missed_0_19,fg_missed_20_29,fg_missed_30_39,fg_missed_40_49,
            fg_missed_50_59,fg_missed_60_,fg_made_list,fg_missed_list,fg_blocked_list,fg_made_distance,fg_missed_distance,
            fg_blocked_distance,pat_made,pat_att,pat_missed,pat_blocked,pat_pct,pt_att,pt_blocked,pt_long,pt_yards,pt_inside_20,
            pt_out_of_bounds,pt_downed,pt_touchback,pt_fair_caught,pt_returned,pt_return_yards,pt_return_tds,pt_net_yards,
            fantasy_points,fantasy_points_ppr
            )
            from stdin with csv header
        '''

        with cur.copy(weekly_query) as copy:
            copy.write(weekly_stats.to_csv(index=False))

        season_query = '''
        COPY nfl_player_seasonal_stats (
            player_id,season,season_type,team,games,completions,attempts,passing_yards,passing_tds,passing_interceptions,sacks_suffered,
            sack_yards_lost,sack_fumbles,sack_fumbles_lost,passing_air_yards,passing_yards_after_catch,passing_first_downs,passing_epa,
            passing_cpoe,passing_2pt_conversions,pacr,passing_10,passing_16,passing_20,passing_40,carries,rushing_yards,rushing_tds,
            rushing_fumbles,rushing_fumbles_lost,rushing_first_downs,rushing_epa,rushing_2pt_conversions,rushing_10,rushing_12,rushing_20,
            rushing_40,receptions,targets,receiving_yards,receiving_tds,receiving_fumbles,receiving_fumbles_lost,
            receiving_air_yards,receiving_yards_after_catch,receiving_first_downs,receiving_epa,receiving_2pt_conversions,receiving_10,
            receiving_16,receiving_20,receiving_40,racr,target_share,
            air_yards_share,wopr,special_teams_tds,def_tackles_solo,def_tackles_with_assist,def_tackle_assists,def_tackles_for_loss,
            def_tackles_for_loss_yards,def_fumbles_forced,def_sacks,def_sack_yards,def_qb_hits,def_interceptions,def_interception_yards,
            def_pass_defended,def_tds,def_fumbles,def_safeties,def_punt_blocks,def_pat_blocks,def_fg_blocks,def_2pt_atts,def_2pt_made,misc_yards,fumble_recovery_own,fumble_recovery_yards_own,fumble_recovery_opp,
            fumble_recovery_yards_opp,fumble_recovery_tds,penalties,penalty_yards,fumbles_forced_by_opp,fumbles_not_forced,fumbles_out_of_bounds,
            fumbles_total,fumbles_lost_total,punt_returns,punt_return_yards,kickoff_returns,
            kickoff_return_yards,fg_made,fg_att,fg_missed,fg_blocked,fg_long,fg_pct,fg_made_0_19,fg_made_20_29,fg_made_30_39,fg_made_40_49,
            fg_made_50_59,fg_made_60_,fg_missed_0_19,fg_missed_20_29,fg_missed_30_39,fg_missed_40_49,fg_missed_50_59,fg_missed_60_,fg_made_list,
            fg_missed_list,fg_blocked_list,fg_made_distance,fg_missed_distance,fg_blocked_distance,pat_made,pat_att,pat_missed,pat_blocked,
            pat_pct,pt_att,pt_blocked,pt_long,pt_yards,pt_inside_20,pt_out_of_bounds,pt_downed,pt_touchback,pt_fair_caught,pt_returned,
            pt_return_yards,pt_return_tds,pt_net_yards,fantasy_points,fantasy_points_ppr
            )
            from stdin with csv header
        '''

        with cur.copy(season_query) as copy:
            copy.write(season_stats.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_player_weekly_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_player_weekly_stats with {count} records')

        query = 'SELECT COUNT(*) FROM nfl_player_seasonal_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_player_seasonal_stats with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_player_week_stats or nfl_player_seasonal_stats: {e}')
        conn.rollback()
        raise e

def seed_projections(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    try:
        query = '''
                SELECT
                w.player_id,
                w.season,
                w.week,
                w.fantasy_points_ppr AS actual_points,
                avg.proj_points
                FROM nfl_player_weekly_stats w
                    JOIN (
                    SELECT player_id, ROUND(AVG(fantasy_points_ppr), 2) AS proj_points
                    FROM nfl_player_weekly_stats
                    WHERE season = 2025
                    GROUP BY player_id
                    ) avg ON w.player_id = avg.player_id
                WHERE w.season = 2025
                AND w.week = 14;
                '''
        cur.execute(query)
        projections = cur.fetchall()
        projections = pd.DataFrame(projections)
        projections.columns = ['player_id', 'season', 'week', 'actual_points', 'proj_points']

        query = '''
        COPY nfl_player_projected_stats (
        player_id, season, week, actual_points, proj_points
        )
        from stdin with csv header
        '''

        with cur.copy(query) as copy:
            copy.write(projections.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_player_projected_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_player_projected_stats with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_player_projected_stats: {e}')
        conn.rollback()
        raise e

def seed_team_stats(cur: psycopg.Connection, conn: psycopg.Connection):
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_team_weekly_stats')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_team_weekly_stats table does not exist. Run schema files first.')

        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_team_seasonal_stats')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_team_season_stats table does not exist. Run schema files first.')

        query = 'select team_id, team_key from nfl_team_info'
        cur.execute(query)
        ids = pd.DataFrame(cur.fetchall(), columns=['team_id', 'team'])

        weekly_stats = normalize_team_codes(pd.read_csv(CSV_DIR / 'nfl/team_weekly_stats.csv'), ['team', 'opponent_team'])
        seasonal_stats = normalize_team_codes(pd.read_csv(CSV_DIR / 'nfl/team_seasonal_stats.csv'), ['team'])

        weekly_stats = ids.merge(weekly_stats, on='team').drop(columns='team')
        seasonal_stats = ids.merge(seasonal_stats, on='team').drop(columns='team')

        weekly_query = '''
        COPY nfl_team_weekly_stats (
            team_id,season,week,season_type,opponent_team,completions,attempts,passing_yards,passing_tds,passing_interceptions,
            sacks_suffered,sack_yards_lost,sack_fumbles,sack_fumbles_lost,passing_air_yards,passing_yards_after_catch,
            passing_first_downs,passing_epa,passing_cpoe,passing_2pt_conversions,passing_10,passing_16,passing_20,passing_40,
            carries,rushing_yards,rushing_tds,rushing_fumbles,rushing_fumbles_lost,rushing_first_downs,rushing_epa,
            rushing_2pt_conversions,rushing_10,rushing_12,rushing_20,rushing_40,receptions,
            targets,receiving_yards,receiving_tds,receiving_fumbles,receiving_fumbles_lost,receiving_air_yards,
            receiving_yards_after_catch,receiving_first_downs,receiving_epa,receiving_2pt_conversions,receiving_10,receiving_16,
            receiving_20,receiving_40,special_teams_tds,
            def_tackles_solo,def_tackles_with_assist,def_tackle_assists,def_tackles_for_loss,def_tackles_for_loss_yards,
            def_fumbles_forced,def_sacks,def_sack_yards,def_qb_hits,def_interceptions,def_interception_yards,def_pass_defended,
            def_tds,def_fumbles,def_safeties,def_punt_blocks,def_pat_blocks,def_fg_blocks,def_2pt_atts,def_2pt_made,misc_yards,fumble_recovery_own,fumble_recovery_yards_own,fumble_recovery_opp,
            fumble_recovery_yards_opp,fumble_recovery_tds,penalties,penalty_yards,timeouts,fumbles_forced_by_opp,fumbles_not_forced,
            fumbles_out_of_bounds,fumbles_total,fumbles_lost_total,punt_returns,punt_return_yards,
            kickoff_returns,kickoff_return_yards,fg_made,fg_att,fg_missed,fg_blocked,fg_long,fg_pct,fg_made_0_19,
            fg_made_20_29,fg_made_30_39,fg_made_40_49,fg_made_50_59,fg_made_60_,fg_missed_0_19,fg_missed_20_29,fg_missed_30_39,
            fg_missed_40_49,fg_missed_50_59,fg_missed_60_,fg_made_list,fg_missed_list,fg_blocked_list,fg_made_distance,
            fg_missed_distance,fg_blocked_distance,pat_made,pat_att,pat_missed,pat_blocked,pat_pct,pt_att,pt_blocked,pt_long,
            pt_yards,pt_inside_20,pt_out_of_bounds,pt_downed,pt_touchback,pt_fair_caught,pt_returned,pt_return_yards,
            pt_return_tds,pt_net_yards
            )
            from stdin with csv header
        '''

        with cur.copy(weekly_query) as copy:
            copy.write(weekly_stats.to_csv(index=False))

        season_query = '''
                COPY nfl_team_seasonal_stats (
                    team_id,season,season_type,games,completions,attempts,passing_yards,passing_tds,passing_interceptions,
                    sacks_suffered,sack_yards_lost,sack_fumbles,sack_fumbles_lost,passing_air_yards,passing_yards_after_catch,
                    passing_first_downs,passing_epa,passing_cpoe,passing_2pt_conversions,passing_10,passing_16,passing_20,
                    passing_40,carries,rushing_yards,rushing_tds,
                    rushing_fumbles,rushing_fumbles_lost,rushing_first_downs,rushing_epa,rushing_2pt_conversions,rushing_10,
                    rushing_12,rushing_20,rushing_40,receptions,
                    targets,receiving_yards,receiving_tds,receiving_fumbles,receiving_fumbles_lost,receiving_air_yards,
                    receiving_yards_after_catch,receiving_first_downs,receiving_epa,receiving_2pt_conversions,receiving_10,
                    receiving_16,receiving_20,receiving_40,
                    special_teams_tds,def_tackles_solo,def_tackles_with_assist,def_tackle_assists,def_tackles_for_loss,
                    def_tackles_for_loss_yards,def_fumbles_forced,def_sacks,def_sack_yards,def_qb_hits,def_interceptions,
                    def_interception_yards,def_pass_defended,def_tds,def_fumbles,def_safeties,def_punt_blocks,def_pat_blocks,def_fg_blocks,def_2pt_atts,def_2pt_made,misc_yards,fumble_recovery_own,
                    fumble_recovery_yards_own,fumble_recovery_opp,fumble_recovery_yards_opp,fumble_recovery_tds,penalties,
                    penalty_yards,timeouts,fumbles_forced_by_opp,fumbles_not_forced,fumbles_out_of_bounds,fumbles_total,
                    fumbles_lost_total,punt_returns,punt_return_yards,kickoff_returns,kickoff_return_yards,fg_made,
                    fg_att,fg_missed,fg_blocked,fg_long,fg_pct,fg_made_0_19,fg_made_20_29,fg_made_30_39,fg_made_40_49,
                    fg_made_50_59,fg_made_60_,fg_missed_0_19,fg_missed_20_29,fg_missed_30_39,fg_missed_40_49,fg_missed_50_59,
                    fg_missed_60_,fg_made_list,fg_missed_list,fg_blocked_list,fg_made_distance,fg_missed_distance,
                    fg_blocked_distance,pat_made,pat_att,pat_missed,pat_blocked,pat_pct,pt_att,pt_blocked,pt_long,pt_yards,
                    pt_inside_20,pt_out_of_bounds,pt_downed,pt_touchback,pt_fair_caught,pt_returned,pt_return_yards,
                    pt_return_tds,pt_net_yards
                    )
                    from stdin with csv header
                '''

        with cur.copy(season_query) as copy:
            copy.write(seasonal_stats.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_team_weekly_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_team_weekly_stats with {count} records')

        query = 'SELECT COUNT(*) FROM nfl_team_seasonal_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_team_seasonal_stats with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_team_weekly_stats or nfl_team_seasonal_stats: {e}')
        conn.rollback()
        raise e

def seed_scoreboard(cur: psycopg.Connection, conn: psycopg.Connection):
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_scoreboard')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_scoreboard table does not exist. Run schema files first.')

        scoreboard = normalize_team_codes(pd.read_csv(CSV_DIR / 'nfl/season_schedule.csv'), ['home_team', 'away_team'])
        query = '''
            copy nfl_scoreboard (
                gameid, season, week, game_datetime, game_state, game_status, period, gameclock, home_team, home_score, away_team, away_score
            )
            from stdin with csv header 
            '''
        with cur.copy(query) as copy:
            copy.write(scoreboard.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_scoreboard'
        cur.execute(query)
        count = cur.fetchone()[0]
        logger.info(f'Seeded nfl_scoreboard with {count} records')

        conn.commit()

    except Exception as e:
        logger.error(f'Error seeding nfl_scoreboard: {e}')
        conn.rollback()
        raise e

def main():
    conn = connect()
    cur = conn.cursor()
    seed_db(cur, conn)
    cur.close()
    conn.close()

if __name__ == '__main__':
    main()
