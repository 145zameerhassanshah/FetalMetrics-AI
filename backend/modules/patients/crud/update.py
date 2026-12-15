"""Update use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.audit import audit
from backend.modules.patients.repository import active_patient
from backend.modules.patients.repository import patient
from backend.modules.patients.validation import values
import time

def update(pid, payload, user):
    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        active_patient(
            con,
            user,
            pid,
        )

        con.execute(
            """
            UPDATE patients
            SET
                full_name = ?,
                date_of_birth = ?,
                phone = ?,
                email = ?,
                address = ?,
                notes = ?,
                updated_at = ?
            WHERE id = ?
              AND organization_id = ?
            """,
            (
                *values(payload),
                int(time.time()),
                pid,
                user.organization_id,
            ),
        )

        audit(
            con,
            user,
            "patient.update",
            pid,
        )

        return patient(
            con,
            user,
            pid,
        )
