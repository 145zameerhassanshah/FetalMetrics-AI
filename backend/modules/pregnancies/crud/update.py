"""Update pregnancy use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.access import require_clinician
from backend.modules.patients.audit import audit
from backend.modules.patients.details import pregnancy_details
from backend.modules.patients.repository import active_patient
from backend.modules.patients.repository import active_pregnancy
from backend.modules.patients.validation import date_text
from backend.modules.patients.validation import resolve_dating_or_422
from backend.modules.patients.validation import validate_resolved_dating
from fastapi import HTTPException
import time

def update_pregnancy(pid, gid, payload, user):
    with database() as con:
        con.execute("BEGIN IMMEDIATE")
        active_patient(con, user, pid)
        record = active_pregnancy(con, pid, gid)
        fields = payload.model_fields_set

        old_lmp = record["lmp_date"]
        old_due = record["estimated_due_date"]
        old_method = record["dating_method"]
        was_confirmed = bool(record["dating_confirmed"])

        lmp = payload.lmp_date if "lmp_date" in fields else old_lmp
        due = payload.estimated_due_date if "estimated_due_date" in fields else old_due
        method = payload.dating_method if "dating_method" in fields else old_method
        notes = payload.notes if "notes" in fields else record["notes"]

        if (method == "lmp" and "estimated_due_date" not in fields
                and (date_text(lmp) != date_text(old_lmp) or method != old_method)):
            due = None

        changed = (
            date_text(lmp) != date_text(old_lmp)
            or date_text(due) != date_text(old_due)
            or method != old_method
        )
        explicit_confirmation = (
            "dating_confirmed" in fields and payload.dating_confirmed
        )

        if explicit_confirmation:
            require_clinician(user)

        if was_confirmed and changed:
            require_clinician(user)
            if not explicit_confirmation:
                raise HTTPException(409, "Confirm the revised pregnancy dating.")

        if was_confirmed and "dating_confirmed" in fields and not payload.dating_confirmed:
            raise HTTPException(409, "Confirmed dating cannot be silently removed.")

        confirmed = was_confirmed or explicit_confirmation

        if changed or explicit_confirmation:
            dating = resolve_dating_or_422(lmp, due, method)
            validated = validate_resolved_dating(
                lmp, dating["estimated_due_date"], dating["dating_method"], confirmed, notes
            )
            lmp = validated.lmp_date
            due = validated.estimated_due_date
            method = validated.dating_method
            notes = validated.notes

        timestamp = int(time.time())
        new_confirmation = bool(explicit_confirmation and (changed or not was_confirmed))
        confirmed_by = user.id if new_confirmation else record["dating_confirmed_by"]
        confirmed_at = timestamp if new_confirmation else record["dating_confirmed_at"]

        con.execute(
            """
            UPDATE pregnancies
            SET lmp_date = ?, estimated_due_date = ?, notes = ?,
                dating_method = ?, dating_confirmed = ?,
                dating_confirmed_by = ?, dating_confirmed_at = ?, updated_at = ?
            WHERE id = ? AND patient_id = ?
            """,
            (date_text(lmp), date_text(due), notes, method, int(confirmed),
             confirmed_by, confirmed_at, timestamp, gid, pid),
        )
        audit(con, user, "pregnancy.update", gid, "pregnancy")
        if new_confirmation:
            audit(con, user, "pregnancy.dating_confirmed", gid, "pregnancy")
        return pregnancy_details(con, pid, gid)
