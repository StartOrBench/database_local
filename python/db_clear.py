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

# Tables Flyway manages that we do NOT want to wipe.
EXCLUDED = {"flyway_schema_history"}


def main() -> None:
    print("Clearing all table data...")
    with psycopg.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASSWORD, dbname=TARGET_DB,
    ) as conn:
        with conn.cursor() as cur:
            # Discover all base tables in the public schema.
            cur.execute(
                """
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                """
            )
            tables = [r[0] for r in cur.fetchall() if r[0] not in EXCLUDED]

            if not tables:
                print("No tables to clear.")
                return

            # TRUNCATE all of them in one statement. CASCADE handles FK order,
            # RESTART IDENTITY resets any serial/identity sequences to 1.
            idents = sql.SQL(", ").join(sql.Identifier(t) for t in tables)
            cur.execute(
                sql.SQL("TRUNCATE TABLE {} RESTART IDENTITY CASCADE").format(idents)
            )
        conn.commit()
    print(f"Cleared {len(tables)} table(s).")