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

    finally:
        cur.close()

def main():
    conn = connect(TARGET_DB)
    seed_db(conn)
    conn.close()

if __name__ == '__main__':
    main()