"""Detail use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.audit import audit
from backend.modules.patients.pregnancy_service import enrich_pregnancy
from backend.modules.patients.repository import get_fetuses
from backend.modules.patients.repository import patient

def detail(pid, user):
    with database() as con:

        record = patient(
            con,
            user,
            pid,
        )

        rows = con.execute(
            """
            SELECT *
            FROM pregnancies
            WHERE patient_id = ?
            ORDER BY pregnancy_number DESC
            """,
            (pid,),
        ).fetchall()

        pregnancies = []

        for row in rows:

            pregnancy = dict(row)

            pregnancy["fetuses"] = get_fetuses(
                con,
                pregnancy["id"],
            )

            pregnancies.append(
                enrich_pregnancy(pregnancy)
            )

        audit(
            con,
            user,
            "patient.view",
            pid,
        )

        return {
            "patient": record,
            "pregnancies": pregnancies,
        }
