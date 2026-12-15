"""Patient module: details."""
from backend.modules.patients.pregnancy_service import enrich_pregnancy
from backend.modules.patients.repository import get_fetuses
from backend.modules.patients.repository import pregnancy_record

def pregnancy_details(con, pid, gid):

    record = pregnancy_record(
        con,
        pid,
        gid,
    )

    record["fetuses"] = get_fetuses(
        con,
        gid,
    )

    return enrich_pregnancy(record)
