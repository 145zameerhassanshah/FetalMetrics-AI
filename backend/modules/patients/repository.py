"""Patient module: repository."""
from fastapi import HTTPException
import uuid

def patient(con, user, pid):

    row = con.execute(
        """
        SELECT *
        FROM patients
        WHERE id = ?
          AND organization_id = ?
        """,
        (
            pid,
            user.organization_id,
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Patient not found.",
        )

    return dict(row)


def active_patient(con, user, pid):

    record = patient(con, user, pid)

    if record["status"] != "active":

        raise HTTPException(
            status_code=409,
            detail=(
                "Restore the archived patient "
                "before making changes."
            ),
        )

    return record


def pregnancy_record(con, pid, gid):

    row = con.execute(
        """
        SELECT *
        FROM pregnancies
        WHERE id = ?
          AND patient_id = ?
        """,
        (
            gid,
            pid,
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Pregnancy record not found.",
        )

    return dict(row)


def active_pregnancy(con, pid, gid):

    record = pregnancy_record(
        con,
        pid,
        gid,
    )

    if record["status"] != "active":

        raise HTTPException(
            status_code=409,
            detail="This pregnancy record is closed.",
        )

    return record


def find_duplicates(
    con,
    user,
    full_name,
    date_of_birth=None,
    phone=None,
):

    return con.execute(
        """
        SELECT
            id,
            patient_code,
            full_name,
            status
        FROM patients
        WHERE organization_id = ?
          AND LOWER(TRIM(full_name)) = LOWER(TRIM(?))
          AND (
              (? IS NOT NULL AND date_of_birth = ?)
              OR
              (? IS NOT NULL AND phone = ?)
          )
        LIMIT 10
        """,
        (
            user.organization_id,
            full_name,
            date_of_birth,
            date_of_birth,
            phone,
            phone,
        ),
    ).fetchall()


def get_fetuses(con, gid):

    return [
        dict(row)
        for row in con.execute(
            """
            SELECT *
            FROM fetuses
            WHERE pregnancy_id = ?
            ORDER BY fetus_number
            """,
            (gid,),
        ).fetchall()
    ]


def create_fetus_records(
    con,
    gid,
    count,
    timestamp,
):

    if count is None:
        return

    for n in range(1, count + 1):

        con.execute(
            """
            INSERT INTO fetuses (
                id,
                pregnancy_id,
                fetus_number,
                label,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                gid,
                n,
                f"Baby {chr(64 + n)}",
                timestamp,
            ),
        )
