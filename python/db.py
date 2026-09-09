from dotenv import load_dotenv
import os
import psycopg

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT')) if os.getenv('PGPORT') else None
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

def connect() -> psycopg.Connection:
    try:
        return psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=TARGET_DB,
        )
    except Exception as e:
        print(f'Error connecting to database: {e}')
        raise