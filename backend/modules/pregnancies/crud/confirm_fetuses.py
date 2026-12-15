"""Confirm fetuses use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.access import require_clinician
from backend.modules.patients.audit import audit
from backend.modules.patients.details import pregnancy_details
from backend.modules.patients.repository import active_patient
from backend.modules.patients.repository import active_pregnancy
from backend.modules.patients.repository import create_fetus_records
from backend.modules.patients.repository import get_fetuses
from fastapi import HTTPException
import time

def confirm_fetuses(pid, gid, payload, user):
    require_clinician(user)

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        active_patient(
            con,
            user,
            pid,
        )

        active_pregnancy(
            con,
            pid,
            gid,
        )

        existing_fetuses = get_fetuses(
            con,
            gid,
        )

        existing_count = len(
            existing_fetuses
        )

        # Preserve established fetus identities.
        # Never delete or reassign existing babies
        # automatically.

        if existing_count > 0:

            if (
                existing_count
                == payload.fetus_count
            ):

                return pregnancy_details(
                    con,
                    pid,
                    gid,
                )

            raise HTTPException(
                status_code=409,
                detail=(
                    "Baby records already exist. "
                    "Changing their number requires "
                    "a controlled clinical correction."
                ),
            )

        timestamp = int(time.time())

        create_fetus_records(
            con=con,
            gid=gid,
            count=payload.fetus_count,
            timestamp=timestamp,
        )

        con.execute(
            """
            UPDATE pregnancies
            SET updated_at = ?
            WHERE id = ?
              AND patient_id = ?
            """,
            (
                timestamp,
                gid,
                pid,
            ),
        )

        audit(
            con,
            user,
            "pregnancy.fetuses_confirmed",
            gid,
            "pregnancy",
        )

        return pregnancy_details(
            con,
            pid,
            gid,
        )
