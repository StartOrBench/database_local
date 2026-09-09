from dotenv import load_dotenv
import os
import psycopg
import logging

load_dotenv()
DB_HOST = os.getenv('PGHOST')
DB_PORT = int(os.getenv('PGPORT')) if os.getenv('PGPORT') else None
DB_USER = os.getenv('PGUSER')
DB_PASSWORD = os.getenv('PGPASSWORD')
TARGET_DB = os.getenv('PGDATABASE')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler('database.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def connect(dbname: str | None = None) -> psycopg.Connection:
    """Connect to PGDATABASE, or to `dbname` when given.

    Creating or dropping the target database has to be done from a different
    one -- pass 'postgres' for that.
    """
    try:
        return psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=dbname or TARGET_DB,
        )
    except Exception as e:
        logger.error(e)
        raise