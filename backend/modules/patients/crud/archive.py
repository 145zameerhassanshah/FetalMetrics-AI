"""Archive use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.audit import audit
from backend.modules.patients.repository import patient
import time

def archive(pid, user):
    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        record = patient(
            con,
            user,
            pid,
        )

        if record["status"] == "archived":

            return {
                "id": pid,
                "status": "archived",
            }

        con.execute(
            """
            UPDATE patients
            SET
                status = 'archived',
                updated_at = ?
            WHERE id = ?
              AND organization_id = ?
            """,
            (
                int(time.time()),
                pid,
                user.organization_id,
            ),
        )

        audit(
            con,
            user,
            "patient.archive",
            pid,
        )

        return {
            "id": pid,
            "status": "archived",
        }
