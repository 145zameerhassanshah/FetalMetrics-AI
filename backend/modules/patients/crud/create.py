"""Create use case; owns its transaction."""
from backend.database.sqlite import database
from backend.modules.patients.audit import audit
from backend.modules.patients.repository import find_duplicates
from backend.modules.patients.repository import patient
from backend.modules.patients.validation import values
from fastapi import HTTPException
import time
import uuid

def create(payload, user):
    pid = str(uuid.uuid4())

    timestamp = int(time.time())

    patient_code = (
        "PT-" +
        uuid.uuid4().hex[:12].upper()
    )

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        duplicates = find_duplicates(
            con,
            user,
            payload.full_name,
            payload.date_of_birth,
            payload.phone,
        )

        if (
            duplicates
            and not payload.confirm_duplicate
        ):

            raise HTTPException(
                status_code=409,
                detail=(
                    "A possible matching patient already exists. "
                    "Search the existing patient records "
                    "before registering a new patient."
                ),
            )

        con.execute(
            """
            INSERT INTO patients (
                id,
                organization_id,
                patient_code,
                full_name,
                date_of_birth,
                phone,
                email,
                address,
                notes,
                status,
                created_by,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?,
                'active', ?, ?, ?
            )
            """,
            (
                pid,
                user.organization_id,
                patient_code,
                *values(payload),
                user.id,
                timestamp,
                timestamp,
            ),
        )

        audit(
            con,
            user,
            "patient.create",
            pid,
        )

        if duplicates:

            audit(
                con,
                user,
                "patient.duplicate_confirmed",
                pid,
            )

        return patient(
            con,
            user,
            pid,
        )
