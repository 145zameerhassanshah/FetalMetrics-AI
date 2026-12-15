"""Get pregnancy use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.audit import audit
from backend.modules.patients.details import pregnancy_details
from backend.modules.patients.repository import patient

def get_pregnancy(pid, gid, user):
    with database() as con:

        patient(
            con,
            user,
            pid,
        )

        result = pregnancy_details(
            con,
            pid,
            gid,
        )

        audit(
            con,
            user,
            "pregnancy.view",
            gid,
            "pregnancy",
        )

        return result
