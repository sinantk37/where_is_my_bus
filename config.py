import psycopg2
from psycopg2 import OperationalError
from dotenv import load_dotenv
import os
import time

load_dotenv()

def get_db():
    database_url = os.getenv("DATABASE_URL")
    retries = 3
    last_error = None

    for attempt in range(retries):
        try:
            if database_url:
                conn = psycopg2.connect(
                    dsn=database_url,
                    connect_timeout=15,
                    keepalives=1,
                    keepalives_idle=30,
                    keepalives_interval=10,
                    keepalives_count=3,
                )
            else:
                conn = psycopg2.connect(
                    host=os.getenv("DB_HOST", "localhost"),
                    port=int(os.getenv("DB_PORT", 5432)),
                    database=os.getenv("DB_NAME", "where_is_my_bus"),
                    user=os.getenv("DB_USER", "postgres"),
                    password=os.getenv("DB_PASSWORD", ""),
                    sslmode=os.getenv("DB_SSLMODE", "require"),
                    connect_timeout=15,
                    keepalives=1,
                    keepalives_idle=30,
                    keepalives_interval=10,
                    keepalives_count=3,
                )
            return conn
        except Exception as e:
            last_error = e
            if attempt < retries - 1:
                time.sleep(1)

    raise OperationalError(f"Could not connect to database after retries: {last_error}")

def release_db(conn):
    try:
        conn.close()
    except Exception:
        pass