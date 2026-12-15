import os
from pathlib import Path
from sqlalchemy.engine import URL
from backend.config.app import ROOT_DIR

class DatabaseConfig:
    DIRECTORY = ROOT_DIR / "data" / "app"
    DATABASE_PATH = Path(os.getenv("FETALMETRICS_DB_PATH", str(DIRECTORY / "fetalmetrics.db"))).expanduser().resolve()
    URL = URL.create(drivername="sqlite+pysqlite", database=str(DATABASE_PATH))
    ECHO = False
    TIMEOUT = 30

database_config = DatabaseConfig()
