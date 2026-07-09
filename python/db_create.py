#!/usr/bin/env python3
from __future__ import annotations
from dotenv import load_dotenv

import os
import sys

import psycopg
from psycopg import sql


# ----------------------------
# CONFIG
# ----------------------------

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT'))
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')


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


def ensure_extensions(dbname: str) -> None:
    """Ensure required extensions exist inside the target DB."""
    with connect(dbname) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
    print("✓ pgcrypto extension ready")


def main() -> int:
    print("Postgres DB setup")
    print(f"Host: {DB_HOST}:{DB_PORT}")
    print(f"User: {DB_USER}")
    print(f"Target DB: {TARGET_DB}")

    ensure_database_exists(TARGET_DB)
    ensure_extensions(TARGET_DB)

    print("\n✅ Database ready. Schema is managed by Flyway on the API side.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())