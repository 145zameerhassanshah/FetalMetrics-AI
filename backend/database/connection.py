
from sqlalchemy import create_engine, event

from backend.config.database import database_config


database_config.DIRECTORY.mkdir(
    parents=True,
    exist_ok=True,
)


engine = create_engine(
    database_config.URL,
    echo=database_config.ECHO,
    connect_args={
        "check_same_thread": False,
        "timeout": database_config.TIMEOUT,
    },
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def configure_sqlite(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA busy_timeout = 30000")

    finally:
        cursor.close()
