import json

from datetime import datetime, timezone

from fastapi import HTTPException

from backend.database.sqlite import database
from backend.config.app import ROOT_DIR


# =====================================================
# RESEARCH STORAGE
# =====================================================

STORAGE = ROOT_DIR / "data" / "study_storage"


# =====================================================
# TIMESTAMP
# =====================================================

def now():

    return datetime.now(
        timezone.utc
    ).isoformat()


# =====================================================
# INITIALIZE RESEARCH TABLES
# =====================================================

def init_study_tables():

    STORAGE.mkdir(
        parents=True,
        exist_ok=True,
    )

    with database() as con:

        con.executescript("""
        CREATE TABLE IF NOT EXISTS studies (
            id TEXT PRIMARY KEY,
            study_code TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            CHECK (status IN ('active', 'archived'))
        );

        CREATE TABLE IF NOT EXISTS study_analyses (
            id TEXT PRIMARY KEY,
            study_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            image_path TEXT NOT NULL,
            overlay_path TEXT,
            model_code TEXT NOT NULL,
            result_status TEXT NOT NULL,
            hc_mm REAL,
            pixel_size_mm REAL NOT NULL,
            image_width INTEGER,
            image_height INTEGER,
            result_json TEXT NOT NULL,

            FOREIGN KEY (study_id)
                REFERENCES studies(id)
        );

        CREATE INDEX IF NOT EXISTS
            idx_study_analyses_study
        ON study_analyses(study_id);
        """)


# =====================================================
# PROTECTED RESEARCH STUDY LOOKUP
# =====================================================

def study_or_404(con, study_id):

    row = con.execute(
        """
        SELECT s.*

        FROM studies s

        WHERE s.id = ?

          AND NOT EXISTS (
              SELECT 1

              FROM examination_links e

              WHERE e.study_id = s.id
          )
        """,
        (
            str(study_id),
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Research study not found.",
        )

    return dict(row)


# =====================================================
# PROTECTED RESEARCH ANALYSIS LOOKUP
# =====================================================

def analysis_or_404(
    con,
    study_id,
    analysis_id,
):

    # Ensure that the requested study belongs
    # to the research module.

    study_or_404(
        con,
        study_id,
    )

    row = con.execute(
        """
        SELECT a.*

        FROM study_analyses a

        WHERE a.id = ?

          AND a.study_id = ?

          AND NOT EXISTS (
              SELECT 1

              FROM examination_links e

              WHERE e.study_id = a.study_id
          )
        """,
        (
            str(analysis_id),
            str(study_id),
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Research analysis not found.",
        )

    return dict(row)


# =====================================================
# SERIALIZE RESEARCH ANALYSIS
# =====================================================

def serialize_analysis(row):

    result = json.loads(
        row["result_json"]
    )

    return {

        "id":
            row["id"],

        "study_id":
            row["study_id"],

        "created_at":
            row["created_at"],

        "model":
            row["model_code"],

        "status":
            row["result_status"],

        "hc_mm":
            row["hc_mm"],

        "pixel_size_mm":
            row["pixel_size_mm"],

        "image_width":
            row["image_width"],

        "image_height":
            row["image_height"],

        "reliability_assessed":
            result.get(
                "reliability_assessed",
                False,
            ),

        "warning":
            result.get("warning"),

        "message":
            result.get("message"),

    }
