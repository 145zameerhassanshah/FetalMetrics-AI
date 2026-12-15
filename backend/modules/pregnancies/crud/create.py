"""Add pregnancy use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.access import require_clinician
from backend.modules.patients.audit import audit
from backend.modules.patients.details import pregnancy_details
from backend.modules.patients.repository import active_patient
from backend.modules.patients.repository import create_fetus_records
from backend.modules.patients.validation import date_text
from backend.modules.patients.validation import resolve_dating_or_422
from backend.modules.patients.validation import validate_resolved_dating
from fastapi import HTTPException
import time
import uuid

def add_pregnancy(pid, payload, user):
    if payload.dating_confirmed:
        require_clinician(user)

    dating = resolve_dating_or_422(
        lmp_date=payload.lmp_date,
        estimated_due_date=(
            payload.estimated_due_date
        ),
        dating_method=payload.dating_method,
    )

    validated = validate_resolved_dating(
        lmp=payload.lmp_date,
        due=dating["estimated_due_date"],
        method=dating["dating_method"],
        confirmed=payload.dating_confirmed,
        notes=payload.notes,
    )

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        active_patient(
            con,
            user,
            pid,
        )

        existing = con.execute(
            """
            SELECT id
            FROM pregnancies
            WHERE patient_id = ?
              AND status = 'active'
            """,
            (pid,),
        ).fetchone()

        if existing:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This patient already has "
                    "an active pregnancy record."
                ),
            )

        number = con.execute(
            """
            SELECT
                COALESCE(
                    MAX(pregnancy_number),
                    0
                ) + 1
            FROM pregnancies
            WHERE patient_id = ?
            """,
            (pid,),
        ).fetchone()[0]

        gid = str(uuid.uuid4())

        timestamp = int(time.time())

        confirmed = (
            validated.dating_confirmed
        )

        con.execute(
            """
            INSERT INTO pregnancies (
                id,
                patient_id,
                pregnancy_number,
                lmp_date,
                estimated_due_date,
                notes,
                status,
                created_at,
                updated_at,
                dating_method,
                dating_confirmed,
                dating_confirmed_by,
                dating_confirmed_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?,
                'active',
                ?, ?, ?, ?, ?, ?
            )
            """,
            (
                gid,
                pid,
                number,
                date_text(validated.lmp_date),
                date_text(
                    validated.estimated_due_date
                ),
                validated.notes,
                timestamp,
                timestamp,
                validated.dating_method,
                int(confirmed),
                user.id if confirmed else None,
                timestamp if confirmed else None,
            ),
        )

        create_fetus_records(
            con=con,
            gid=gid,
            count=payload.fetus_count,
            timestamp=timestamp,
        )

        audit(
            con,
            user,
            "pregnancy.create",
            gid,
            "pregnancy",
        )

        if confirmed:

            audit(
                con,
                user,
                "pregnancy.dating_confirmed",
                gid,
                "pregnancy",
            )

        return pregnancy_details(
            con,
            pid,
            gid,
        )
