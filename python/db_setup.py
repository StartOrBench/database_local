#!/usr/bin/env python3
from __future__ import annotations
from dotenv import load_dotenv

import os
import sys
from pathlib import Path
from typing import Iterable, Sequence

import psycopg
from psycopg import sql


# ----------------------------
# CONFIG (edit these)
# ----------------------------

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

# Where your SQL lives (example folders)
BASE_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = BASE_DIR / "sql"

# Define EXACT execution order manually.
# Use relative paths from SQL_DIR (or absolute paths if you want).
RUN_ORDER: Sequence[Path] = [
    # Tables to be built
    Path("schema/v1__nfl_player_id_link.sql"),
    Path("schema/v2__fantasy_leagues.sql"),
    Path("schema/v3__users.sql"),
    Path("schema/roles.sql"),
    Path("schema/user_roles.sql"),
    Path("schema/nfl_team_info.sql"),
    Path("schema/nfl_player_info.sql"),
    Path("schema/nfl_defenses.sql"),
    Path("schema/fantasy_team_info.sql"),
    Path("schema/fantasy_rosters.sql"),
    Path("schema/nfl_player_weekly_stats.sql"),
    Path("schema/nfl_player_season_stats.sql"),
    Path("schema/nfl_player_projected_stats.sql"),
    Path("schema/nfl_team_weekly_stats.sql"),
    Path("schema/nfl_team_seasonal_stats.sql"),
]


# ----------------------------
# IMPLEMENTATION
# ----------------------------

def connect(dbname: str) -> psycopg.Connection:
    return psycopg.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=dbname,
    )


def ensure_database_exists(dbname: str) -> None:
    """
    Creates the database if missing. Connects to 'postgres' maintenance DB.
    Requires privileges to CREATE DATABASE.
    """
    with connect("postgres") as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (dbname,))
            exists = cur.fetchone() is not None
            if exists:
                print(f"✓ Database exists: {dbname}")
                return

            print(f"… Creating database: {dbname}")
            # Use Identifier to safely inject db name
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
            print(f"✓ Created database: {dbname}")


def read_sql_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise FileNotFoundError(f"SQL file not found: {path}") from None


def split_sql_statements(script: str) -> list[str]:
    """
    Minimal splitter: executes the whole file as one command by default.
    For most Postgres scripts, executing as one string is fine.
    If you *need* statement-by-statement (rare), implement a real parser.
    """
    return [script.strip()] if script.strip() else []


def run_files_in_order(dbname: str, files: Iterable[Path]) -> None:
    with connect(dbname) as conn:
        # Important: keep transactional by default.
        # If a file needs CREATE DATABASE or similar, keep it separate.
        with conn.cursor() as cur:
            for rel_path in files:
                file_path = rel_path
                if not file_path.is_absolute():
                    file_path = SQL_DIR / rel_path

                print(f"\n==> Running: {file_path}")
                sql_text = read_sql_file(file_path)

                statements = split_sql_statements(sql_text)
                if not statements:
                    print("   (skipped: empty)")
                    continue

                try:
                    for stmt in statements:
                        cur.execute(stmt)
                    conn.commit()
                    print("   ✓ OK")
                except Exception as e:
                    conn.rollback()
                    print("   ✗ FAILED")
                    print(f"   Error: {e.__class__.__name__}: {e}")
                    print("   Rolling back and stopping.")
                    raise


def main() -> int:
    # Basic sanity
    if not SQL_DIR.exists():
        print(f"SQL_DIR does not exist: {SQL_DIR}", file=sys.stderr)
        return 2

    # Print config summary
    print("Postgres SQL runner")
    print(f"Host: {DB_HOST}:{DB_PORT}")
    print(f"User: {DB_USER}")
    print(f"Target DB: {TARGET_DB}")
    print(f"SQL dir: {SQL_DIR}")

    # Create DB if needed
    ensure_database_exists(TARGET_DB)

    # Ensure pgcrypto is available for gen_random_uuid()
    with connect(TARGET_DB) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
    print("✓ pgcrypto extension ready")

    # Run scripts
    try:
        run_files_in_order(TARGET_DB, RUN_ORDER)
    except Exception:
        return 1

    print("\n✅ All SQL files executed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
