"""List patients use case; owns its transaction."""
from backend.database.sqlite import database

PAGE_SIZE = 50

def list_patients(q, archived, offset, user):
    escaped = (
        q.strip()
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )

    term = f"%{escaped}%"

    where = """
        organization_id = ?
        AND status = ?
        AND (
            full_name LIKE ? ESCAPE '\\'
            OR patient_code LIKE ? ESCAPE '\\'
            OR phone LIKE ? ESCAPE '\\'
        )
    """

    args = (
        user.organization_id,
        "archived" if archived else "active",
        term,
        term,
        term,
    )

    with database() as con:

        rows = con.execute(
            f"""
            SELECT
                id,
                patient_code,
                full_name,
                date_of_birth,
                phone,
                email,
                address,
                notes,
                status,
                created_at,
                updated_at
            FROM patients
            WHERE {where}
            ORDER BY created_at DESC, id
            LIMIT ? OFFSET ?
            """,
            (
                *args,
                PAGE_SIZE,
                offset,
            ),
        ).fetchall()

        total = con.execute(
            f"""
            SELECT COUNT(*)
            FROM patients
            WHERE {where}
            """,
            args,
        ).fetchone()[0]

        return {
            "patients": [
                dict(row)
                for row in rows
            ],
            "total": total,
            "page_size": PAGE_SIZE,
            "offset": offset,
        }
