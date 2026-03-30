from pathlib import Path
import pandas as pd
import os
import psycopg
from psycopg import sql

#Assumes DB exists locally!

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent
CSV_DIR = BASE_DIR / 'csv'

DB_HOST = os.getenv('PGHOST', 'localhost')
DB_PORT = int(os.getenv('PGPORT', '5433'))
DB_USER = os.getenv('PGUSER', 'postgres')
DB_PASSWORD = os.getenv('PGPASSWORD', '')

# Target database to create/use
TARGET_DB = os.getenv('PGDATABASE', 'startorbench')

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

def seed_db(conn: psycopg.Connection) -> None:
    cur = conn.cursor()

    #SEED NFL TEAMS
    try:
        # Check if nfl_teams table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_teams')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_teams table does not exist. Run schema files first.')

        # Clear existing data
        query = 'DELETE FROM nfl_teams'
        cur.execute(query)
        print('Cleared existing nfl_teams data')

        # Seed nfl_teams
        query = '''
        COPY nfl_teams (
            team_key, team_id, city, nickname, full_name, conference, division,
            bye_week, head_coach, off_coord, def_coord, st_coord,
            off_scheme, def_scheme, color1, color2, color3, color4,
            logo_url
        )
        FROM STDIN WITH CSV HEADER
        '''
        with open(CSV_DIR / 'AllTeams.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM nfl_teams'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded nfl_teams with {count} records')

        conn.commit()
    except Exception as e:
        print(f'Error seeding nfl_teams: {e}')
        conn.rollback()
        raise e


    #SEED NFL PLAYERS
    try:
        # Check if nfl_players table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='nfl_players')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_players table does not exist. Run schema files first.')

        # Clear existing data
        query = 'DELETE FROM nfl_players'
        cur.execute(query)
        print('Cleared existing nfl_players data')

        # Seed nfl_teams
        query = '''
        COPY nfl_players (
            sleeper_id, team_key, number, first_name, last_name, full_name,
            position, pos_category, active, status, height, weight,
            birthdate, experience, headshot_url
        )
        FROM STDIN WITH CSV HEADER
        '''
        with open(CSV_DIR / 'AllPlayers.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM nfl_players'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded nfl_players with {count} records')

        conn.commit()
    except Exception as e:
        print(f'Error seeding nfl_players: {e}')
        conn.rollback()
        raise e

    #SEED USERS
    try:
        # Check if users table exists
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='sob_users')")
        if not cur.fetchone()[0]:
            raise Exception('nfl_players table does not exist. Run schema files first.')

        query = "DELETE FROM sob_users"
        cur.execute(query)
        print('Cleared existing sob_user data')

        query = "insert into sob_users (email, first_name, last_name) values ('fake@email.com', 'fake', 'user')"
        cur.execute(query)

        query = 'SELECT COUNT(*) FROM sob_users'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded users with {count} records')

        conn.commit()
    except Exception as e:
        print(f'Error seeding users: {e}')
        conn.rollback()
        raise e


    #SEED USERS' LEAGUES
    #the user is already logged in to SOB - this simulates them linking their Sleeper account
    #all of which is done in sleeper_rosters_grab, just need to integrate that
    sleeper_username = 'zang173'
    sleeper_id = 996141837163364352
    df = pd.read_csv(CSV_DIR / 'SleeperUserLeagues.csv')
    leagues = df['league_id'].tolist()

    try:
        # Seed user's fantasy leagues
        query = '''
                COPY fantasy_leagues (
                    league_id, season, league_name, roster_size, num_teams, league_rules, draft_id
                )
                FROM STDIN WITH CSV HEADER
                '''
        with open(CSV_DIR / 'SleeperUserLeagues.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        query = 'SELECT COUNT(*) FROM fantasy_leagues'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded fantasy_leagues with {count} records')

        #get sob user id
        query = "select user_id from sob_users where email='fake@email.com'"
        cur.execute(query)
        sob_id = cur.fetchone()[0]

        for league in leagues:
            query = "insert into sob_user_teams (sob_user_id, league_id) values (%s, %s)"
            params = sob_id, league
            cur.execute(query, params)

        query = 'SELECT COUNT(*) FROM sob_user_teams'
        cur.execute(query)
        count = cur.fetchone()[0]
        print(f'Seeded sob_user_teams with {count} records')
        conn.commit()

    except Exception as e:
        print(f'Error seeding sob_user_teams: {e}')
        conn.rollback()
        raise e

    finally:
        cur.close()
def main():
    conn = connect(TARGET_DB)
    seed_db(conn)
    conn.close()

if __name__ == '__main__':
    main()