import os
import psycopg
from psycopg import sql

DB_HOST = os.getenv('PGHOST', 'localhost')
DB_PORT = int(os.getenv('PGPORT', '5432'))
DB_USER = os.getenv('PGUSER', 'postgres')
DB_PASSWORD = os.getenv('PGPASSWORD', 'postgres')
TARGET_DB = os.getenv('PGDATABASE', 'startorbench')

TABLES = [
    'fantasy_rosters',
    'fantasy_team_info',
    'fantasy_leagues',
    'nfl_player_season_stats',
    'nfl_player_weekly_stats',
    'nfl_player_projected_stats',
    'nfl_players',
    'nfl_defenses',
    'nfl_player_id_link',
    'nfl_teams',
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
    print('Done. Run your schema SQL files to recreate tables, then db_seed.py.')

if __name__ == '__main__':
    main()
