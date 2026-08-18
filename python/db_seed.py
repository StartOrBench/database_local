from pathlib import Path
import pandas as pd
import os
import psycopg
from psycopg import sql
from dotenv import load_dotenv

#Assumes DB exists locally!

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

# ------
# IMPLEMENTATION
# ------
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

def seed_db(cur: psycopg.Connection.cursor, conn: psycopg.Connection) -> None:
    seed_nflteams(cur, conn)
    seed_playerids(cur, conn)
    seed_nflplayers(cur, conn)
    seed_users(cur, conn) #queries for user creation/login here
    seed_userleagues_rosters(cur, conn) #user linking their third party leagues, seeding league and roster
    seed_player_stats(cur, conn)
    seed_projections(cur, conn)
    seed_team_stats(cur, conn)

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
        print(f'Seeded nfl_team_info with {count} records')

        df = pd.read_csv(CSV_DIR / 'nfl/AllTeams.csv')
        df = df['team_key'].rename('team_abbr')

        query = 'copy nfl_defenses (team_abbr) from stdin with csv header'

        with cur.copy(query) as copy:
            copy.write(df.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM nfl_defenses'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded nfl_defenses with {count} records')

    except Exception as e:
        print(f'Error seeding nfl_teams or nfl_defenses: {e}')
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
        print(f'Seeded nfl_player_id_link with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding nfl_player_id_link: {e}')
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
        print(f'Seeded nfl_player_info with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding nfl_player_info: {e}')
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
        print(f'Seeded users with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding users: {e}')
        conn.rollback()
        raise e

def seed_userleagues_rosters(cur: psycopg.Connection.cursor, conn: psycopg.Connection):
    #user enters this information
    sleeper_username = 'zang173'
    sleeper_id = 996141837163364352

    #then we use that to hit Sleeper's API and get all their league info
    df = pd.read_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv')
    leagues = df['league_id'].tolist()

    #since they're logged in, we know their username
    username = 'fakeuser'

    try:
        '''
        --- LEAGUES ---
        '''
        query = '''
                    COPY fantasy_leagues (
                        league_id, season, league_name, roster_size, num_teams, current_week, league_rules, draft_id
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

        # get sob user id
        query = "select user_id from users where username=(%s)"
        cur.execute(query, (username,))
        userid = cur.fetchone()[0]

        for league in leagues:
            try:
                teaminfo = pd.read_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(league) + 'TeamInfo.csv'))
                teaminfo = teaminfo[teaminfo['user_id'] == sleeper_id].rename(columns={'fpts': 'tot_points', 'display_name': 'owner_name'})
                teaminfo['user_id'] = userid
                teaminfo['league_id'] = league
                teaminfo = teaminfo[['user_id', 'league_id', 'tot_points', 'wins', 'losses', 'team_name', 'owner_name']]

            except FileNotFoundError:
                continue

            query = '''
                    COPY fantasy_team_info (
                    user_id, league_id, tot_points, wins, losses, team_name, owner_name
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

        '''
        --- ROSTERS ---
        '''

        for league in leagues:
            user_teamid_query = "select user_team_id from fantasy_team_info where user_id=(%s) and league_id=(%s)"
            params = [userid, league]
            cur.execute(user_teamid_query, params)
            try:
                team_id = cur.fetchone()[0]
            except TypeError:
                continue

            try:
                df = pd.read_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(league) + 'Rosters.csv'))
            except FileNotFoundError:
                continue

            df = df[df['owner_id'] == sleeper_id]
            player_ids = df['player_id']
            starters = df['is_starter']

            numeric_mask = pd.to_numeric(player_ids, errors='coerce').notna()
            player_ids = player_ids[numeric_mask]
            player_starters = starters[numeric_mask]

            player_ids_list = player_ids.tolist()

            user_roster = pd.DataFrame({
                'roster_id': [team_id] * len(player_ids_list),
                'sleeper_id': player_ids_list,
                'is_starter': player_starters.tolist()
            })

            query = """
                SELECT l.player_id, l.sleeper_id FROM nfl_player_id_link l
                INNER JOIN nfl_player_info p ON l.player_id = p.player_id
                WHERE l.sleeper_id = ANY(%s)
            """
            cur.execute(query, (player_ids_list,))
            link_ids = cur.fetchall()

            link_ids = pd.DataFrame(link_ids, columns=['player_id', 'sleeper_id'])
            user_roster['sleeper_id'] = user_roster['sleeper_id'].astype(int)
            user_roster = pd.merge(user_roster, link_ids, on='sleeper_id')
            user_roster = user_roster[['roster_id', 'player_id', 'is_starter']]

            def_mask = ~df['player_id'].apply(lambda x: str(x).isdigit())
            def_keys = df.loc[def_mask, ['player_id', 'is_starter']].rename(columns={'player_id': 'team_abbr'})

            query = 'SELECT * FROM nfl_defenses'
            cur.execute(query)
            def_ids = cur.fetchall()

            def_ids = pd.DataFrame(def_ids, columns=['def_id', 'team_abbr'])
            def_link = pd.merge(def_ids, def_keys, on='team_abbr')
            user_defs = pd.DataFrame({
                'roster_id': [team_id] * len(def_link),
                'def_id': def_link['def_id'],
                'is_starter': def_link['is_starter']
            })

            user_roster = pd.concat([user_roster, user_defs], ignore_index=True)
            user_roster = user_roster[['roster_id', 'player_id', 'def_id', 'is_starter']]

            query = '''
                            COPY fantasy_rosters (roster_id, player_id, def_id, is_starter)
                            FROM STDIN WITH CSV HEADER    
                            '''

            with cur.copy(query) as copy:
                copy.write(user_roster.to_csv(index=False))

        query = 'SELECT COUNT(*) FROM fantasy_rosters'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_rosters with {count} records')
        conn.commit()

    except Exception as e:
        print(f'Error seeding fantasy_team_info or fantasy_rosters: {e}')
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
        print(f'Seeded nfl_player_weekly_stats with {count} records')

        query = 'SELECT COUNT(*) FROM nfl_player_seasonal_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded nfl_player_seasonal_stats with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding nfl_player_week_stats or nfl_player_seasonal_stats: {e}')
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
        print(f'Seeded nfl_player_projected_stats with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding nfl_player_projected_stats: {e}')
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

        weekly_stats = pd.read_csv(CSV_DIR / 'nfl/team_weekly_stats.csv')
        seasonal_stats = pd.read_csv(CSV_DIR / 'nfl/team_seasonal_stats.csv')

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
        print(f'Seeded nfl_team_weekly_stats with {count} records')

        query = 'SELECT COUNT(*) FROM nfl_team_seasonal_stats'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded nfl_team_seasonal_stats with {count} records')

        conn.commit()

    except Exception as e:
        print(f'Error seeding nfl_team_weekly_stats or nfl_team_seasonal_stats: {e}')
        conn.rollback()
        raise e

def main():
    conn = connect(TARGET_DB)
    cur = conn.cursor()
    seed_db(cur, conn)
    cur.close()
    conn.close()

if __name__ == '__main__':
    main()
