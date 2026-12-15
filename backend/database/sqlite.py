import sqlite3
from contextlib import contextmanager
from backend.config.database import database_config

DB_PATH = database_config.DATABASE_PATH

def connect():
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    con = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 30000")

    return con


@contextmanager
def database():
    con = connect()

    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


