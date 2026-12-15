"""Close pregnancy use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.access import require_clinician
from backend.modules.patients.audit import audit
from backend.modules.patients.repository import active_patient
from backend.modules.patients.repository import active_pregnancy
import time

def close_pregnancy(pid, gid, user):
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

        con.execute(
            """
            UPDATE pregnancies
            SET
                status = 'closed',
                updated_at = ?
            WHERE id = ?
              AND patient_id = ?
            """,
            (
                int(time.time()),
                gid,
                pid,
            ),
        )

        audit(
            con,
            user,
            "pregnancy.close",
            gid,
            "pregnancy",
        )

        return {
            "id": gid,
            "status": "closed",
        }
