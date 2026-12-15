"""Research schema; connection is shared by all modules."""
from backend.database.sqlite import DB_PATH, connect, database

def initialize_database():
    with database() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS experiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            model_name TEXT NOT NULL,
            dataset_name TEXT NOT NULL,
            dataset_split TEXT NOT NULL,
            epochs INTEGER NOT NULL,
            checkpoint_path TEXT,
            checkpoint_sha256 TEXT,
            source_csv TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            imported_at TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            reference_hc_mm REAL NOT NULL,
            predicted_hc_mm REAL,
            absolute_error_mm REAL,
            dice REAL,
            status TEXT NOT NULL,

            FOREIGN KEY(experiment_id)
                REFERENCES experiments(id)
                ON DELETE CASCADE,

            UNIQUE(experiment_id, filename)
        );

        CREATE INDEX IF NOT EXISTS
            idx_predictions_experiment
        ON predictions(experiment_id);

        CREATE INDEX IF NOT EXISTS
            idx_predictions_error
        ON predictions(
            experiment_id,
            absolute_error_mm
        );
        """)
