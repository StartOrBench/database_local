import os
from dotenv import load_dotenv
import psycopg
from psycopg import sql

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

TABLES = [
    'fantasy_rosters',
    'fantasy_team_info',
    'fantasy_leagues',
    'nfl_player_seasonal_stats',
    'nfl_player_weekly_stats',
    'nfl_player_projected_stats',
    'nfl_player_info',
    'nfl_defenses',
    'nfl_player_id_link',
    'nfl_team_info',
    'nfl_team_weekly_stats',
    'nfl_team_seasonal_stats',
    'user_roles',
    'users',
    'roles',
]

def main():
    conn = psycopg.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASSWORD, dbname=TARGET_DB,
    )
    cur = conn.cursor()
    for table in TABLES:
        cur.execute(
            sql.SQL('DROP TABLE IF EXISTS {} CASCADE').format(sql.Identifier(table))
        )
        print(f'Dropped {table}')
    conn.commit()
    cur.close()
    conn.close()
    print('Done. Run your schema SQL files to recreate tables, then nfl_seed.py.')

if __name__ == '__main__':
    main()
