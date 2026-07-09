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


def main() -> None:
    print("Destroying...")
    # Connect to maintenance DB, not the one we're dropping. Autocommit required.
    with psycopg.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASSWORD, dbname="postgres", autocommit=True,
    ) as conn:
        with conn.cursor() as cur:
            # Terminate other connections to the target, or the DROP will block/fail.
            cur.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid();",
                (TARGET_DB,),
            )
            cur.execute(
                sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(TARGET_DB))
            )
    print("Finished")