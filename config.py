import psycopg2
from psycopg2 import pool, OperationalError
from dotenv import load_dotenv
import os
import time

load_dotenv()

_pool = None

def _build_pool():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=5,
            dsn=database_url,
            connect_timeout=15,
            keepalives=1,
            keepalives_idle=30,
            keepalives_interval=10,
            keepalives_count=3,
        )
    return psycopg2.pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=5,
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

def get_pool():
    global _pool
    if _pool is None or _pool.closed:
        _pool = _build_pool()
    return _pool

def get_db():
    global _pool
    retries = 3
    for attempt in range(retries):
        try:
            conn = get_pool().getconn()
            # Check connection is not closed
            if conn.closed:
                raise OperationalError("Connection closed")
            # Reset any broken transaction state
            try:
                conn.reset()
            except Exception:
                raise OperationalError("Connection reset failed")
            # Verify connection is alive
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            return conn
        except Exception:
            # Rebuild the entire pool
            try:
                _pool.closeall()
            except Exception:
                pass
            _pool = None
            if attempt < retries - 1:
                time.sleep(1)
    raise OperationalError("Could not connect to database after retries")

def release_db(conn):
    try:
        if not conn.closed:
            conn.rollback()  # clear any pending transaction
        get_pool().putconn(conn)
    except Exception:
        try:
            conn.close()
        except Exception:
            pass