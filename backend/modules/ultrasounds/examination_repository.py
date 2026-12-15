import json
import time
import uuid

from datetime import date

from fastapi import HTTPException

from backend.database.sqlite import database

from backend.modules.patients.pregnancy_service import (
    calculate_gestational_age,
    dating_requires_review,
)

from .repository import now


PAGE_SIZE = 50

API_PREFIX = "/api/v1/examinations"


# =====================================================
# ACCESS CONTROL
# =====================================================

def require_access(user):

    if user.role not in ("admin", "clinician"):

        raise HTTPException(
            status_code=403,
            detail="Examination access is restricted.",
        )


# =====================================================
# AUDIT LOGGING
# =====================================================

def audit(con, user, action, resource_id):

    con.execute(
        """
        INSERT INTO audit_logs (
            id,
            organization_id,
            user_id,
            action,
            resource_type,
            resource_id,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            user.organization_id,
            user.id,
            action,
            "examination",
            resource_id,
            int(time.time()),
        ),
    )


# =====================================================
# PATIENT AND BABY VALIDATION
# =====================================================

def get_fetus_context(
    con,
    user,
    patient_id,
    pregnancy_id,
    fetus_id,
    require_active=False,
):

    require_access(user)

    row = con.execute(
        """
        SELECT
            p.id AS patient_id,
            p.patient_code,
            p.full_name,
            p.status AS patient_status,

            g.id AS pregnancy_id,
            g.pregnancy_number,
            g.status AS pregnancy_status,
            g.lmp_date,
            g.estimated_due_date,
            g.dating_method,
            g.dating_confirmed,

            f.id AS fetus_id,
            f.fetus_number,
            f.label AS fetus_label

        FROM fetuses f

        JOIN pregnancies g
            ON g.id = f.pregnancy_id

        JOIN patients p
            ON p.id = g.patient_id

        WHERE p.organization_id = ?
          AND p.id = ?
          AND g.id = ?
          AND f.id = ?
        """,
        (
            user.organization_id,
            str(patient_id),
            str(pregnancy_id),
            str(fetus_id),
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Patient or baby record not found.",
        )

    record = dict(row)

    if require_active:

        if record["patient_status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Restore the patient before adding examinations.",
            )

        if record["pregnancy_status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="An active pregnancy is required.",
            )

    return record


# =====================================================
# BASE EXAMINATION QUERY
# =====================================================

EXAMINATION_SELECT = """
    SELECT
        s.id,
        s.study_code,
        s.status,
        s.created_at,
        s.updated_at,

        e.examination_date,
        e.laboratory_name,

        p.id AS patient_id,
        p.patient_code,
        p.full_name,
        p.date_of_birth,
        p.status AS patient_status,

        g.id AS pregnancy_id,
        g.pregnancy_number,
        g.status AS pregnancy_status,
        g.lmp_date,
        g.estimated_due_date,
        g.dating_method,
        g.dating_confirmed,

        f.id AS fetus_id,
        f.fetus_number,
        f.label AS fetus_label,

        (
            SELECT COUNT(*)
            FROM examination_images i
            WHERE i.study_id = s.id
        ) AS image_count,

        (
            SELECT COUNT(*)
            FROM examination_images i
            WHERE i.study_id = s.id
              AND i.analysis_status = 'completed'
        ) AS completed_count

    FROM studies s

    JOIN examination_links e
        ON e.study_id = s.id

    JOIN fetuses f
        ON f.id = e.fetus_id

    JOIN pregnancies g
        ON g.id = f.pregnancy_id

    JOIN patients p
        ON p.id = g.patient_id
"""


# =====================================================
# GESTATIONAL AGE AT EXAMINATION
# =====================================================

def examination_gestational_age(record):

    if dating_requires_review(record):

        return None

    due = record.get("estimated_due_date")

    examination_date = record.get(
        "examination_date"
    )

    if not due or not examination_date:

        return None

    result = calculate_gestational_age(
        due,
        examination_date,
    )

    if result is None:

        return None

    result["dating_confirmed"] = bool(
        record.get("dating_confirmed")
    )

    return result


# =====================================================
# EXAMINATION SERIALIZATION
# =====================================================

def serialize_examination(row):

    record = dict(row)

    return {

        "id": record["id"],

        "study_code": record["study_code"],

        "status": record["status"],

        "examination_date":
            record["examination_date"],

        "laboratory_name":
            record["laboratory_name"],

        "patient": {

            "id": record["patient_id"],

            "patient_code":
                record["patient_code"],

            "full_name":
                record["full_name"],

            "date_of_birth":
                record["date_of_birth"],

            "status":
                record["patient_status"],

        },

        "pregnancy": {

            "id":
                record["pregnancy_id"],

            "pregnancy_number":
                record["pregnancy_number"],

            "status":
                record["pregnancy_status"],

            "lmp_date":
                record["lmp_date"],

            "estimated_due_date":
                record["estimated_due_date"],

            "dating_method":
                record["dating_method"],

            "dating_confirmed":
                bool(record["dating_confirmed"]),

        },

        "fetus": {

            "id":
                record["fetus_id"],

            "fetus_number":
                record["fetus_number"],

            "label":
                record["fetus_label"],

        },

        "gestational_age":
            examination_gestational_age(record),

        "image_count":
            record["image_count"],

        "completed_count":
            record["completed_count"],

        "created_at":
            record["created_at"],

        "updated_at":
            record["updated_at"],

    }


# =====================================================
# SECURE EXAMINATION LOOKUP
# =====================================================

def examination_or_404(
    con,
    user,
    examination_id,
    require_active=False,
):

    require_access(user)

    row = con.execute(
        EXAMINATION_SELECT + """
        WHERE s.id = ?
          AND p.organization_id = ?
        """,
        (
            str(examination_id),
            user.organization_id,
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Examination not found.",
        )

    record = dict(row)

    if require_active:

        if record["status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Examination is archived.",
            )

        if record["patient_status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Patient is archived.",
            )

        if record["pregnancy_status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Pregnancy is closed.",
            )

    return record


# =====================================================
# REGISTER EXAMINATION
# =====================================================

def create_examination(user, payload):

    require_access(user)

    examination_id = str(uuid.uuid4())

    study_code = (
        "US-" + uuid.uuid4().hex[:12].upper()
    )

    timestamp = now()

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        context = get_fetus_context(
            con,
            user,
            payload.patient_id,
            payload.pregnancy_id,
            payload.fetus_id,
            require_active=True,
        )

        examination_date = (
            payload.examination_date
        )

        if examination_date > date.today():

            raise HTTPException(
                status_code=422,
                detail="Invalid examination date.",
            )

        con.execute(
            """
            INSERT INTO studies (
                id,
                study_code,
                created_at,
                updated_at,
                status
            )
            VALUES (?, ?, ?, ?, 'active')
            """,
            (
                examination_id,
                study_code,
                timestamp,
                timestamp,
            ),
        )

        con.execute(
            """
            INSERT INTO examination_links (
                study_id,
                fetus_id,
                examination_date,
                laboratory_name,
                created_by,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                examination_id,
                context["fetus_id"],
                examination_date.isoformat(),
                payload.laboratory_name,
                user.id,
                int(time.time()),
            ),
        )

        audit(
            con,
            user,
            "examination.create",
            examination_id,
        )

        record = examination_or_404(
            con,
            user,
            examination_id,
        )

        result = serialize_examination(record)

        result["images"] = []

        return result


# =====================================================
# IMAGE SERIALIZATION
# =====================================================

def measurement_metadata(row):
    try:
        data = json.loads(dict(row).get("result_json") or "{}")
        # Revalidate previously saved bands rather than trusting stale result JSON.
        from backend.ai.reliability import reference_band_for_hash
        record = dict(row)
        band = None
        if data.get("reference_error_band") and record.get("hc_mm") is not None and record.get("calibration_source") == "HC18_REFERENCE":
            band = reference_band_for_hash(record.get("sha256"), record.get("pixel_size_mm"), {
                "architecture": "CSM" if str(data.get("model", "")).startswith("CSM-") else None,
                "checkpoint_sha256": data.get("checkpoint_sha256"),
                "code": data.get("model"),
            })
        return {"technical_quality": data.get("technical_quality"), "reference_error_band": band}
    except (ValueError, TypeError, AttributeError):
        return {"technical_quality": None, "reference_error_band": None}


def serialize_image(row):

    record = dict(row)

    examination_id = record["study_id"]

    image_id = record["id"]

    base_url = (
        f"{API_PREFIX}/{examination_id}"
        f"/images/{image_id}"
    )

    return {

        "id":
            image_id,

        "study_id":
            examination_id,

        "original_filename":
            record["original_filename"],

        "mime_type":
            record["mime_type"],

        "file_size":
            record["file_size"],

        "image_width":
            record["image_width"],

        "image_height":
            record["image_height"],

        "analysis_status":
            record["analysis_status"],

        "calibration_source":
            record["calibration_source"],

        "pixel_size_mm":
            record["pixel_size_mm"],

        "hc_mm":
            record["hc_mm"],

        "model_code":
            record["model_code"],

        "analysis_message":
            record["analysis_message"],

        **measurement_metadata(record),

        "original_url":
            f"{base_url}/original",

        "overlay_url":
            f"{base_url}/overlay"
            if record["overlay_key"]
            else None,

        "created_at":
            record["created_at"],

        "updated_at":
            record["updated_at"],

    }


# =====================================================
# SECURE IMAGE LOOKUP
# =====================================================

def image_or_404(
    con,
    user,
    examination_id,
    image_id,
    require_active=False,
):

    examination_or_404(
        con,
        user,
        examination_id,
        require_active=require_active,
    )

    row = con.execute(
        """
        SELECT *
        FROM examination_images
        WHERE id = ?
          AND study_id = ?
        """,
        (
            str(image_id),
            str(examination_id),
        ),
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Ultrasound image not found.",
        )

    return dict(row)


# =====================================================
# EXAMINATION DETAILS
# =====================================================

def get_examination(user, examination_id):

    with database() as con:

        record = examination_or_404(
            con,
            user,
            examination_id,
        )

        images = con.execute(
            """
            SELECT *
            FROM examination_images
            WHERE study_id = ?
            ORDER BY created_at DESC, id
            """,
            (str(examination_id),),
        ).fetchall()

        result = serialize_examination(record)

        result["images"] = [
            serialize_image(row)
            for row in images
        ]

        audit(
            con,
            user,
            "examination.view",
            str(examination_id),
        )

        return result


# =====================================================
# LIST AND SEARCH EXAMINATIONS
# =====================================================

def list_examinations(
    user,
    q="",
    patient_id=None,
    pregnancy_id=None,
    fetus_id=None,
    archived=False,
    offset=0,
    page_size=PAGE_SIZE,
):

    require_access(user)

    offset = max(0, int(offset))

    page_size = max(
        1,
        min(100, int(page_size)),
    )

    conditions = [
        "p.organization_id = ?",
        "s.status = ?",
    ]

    parameters = [
        user.organization_id,
        "archived" if archived else "active",
    ]

    if patient_id:

        conditions.append("p.id = ?")

        parameters.append(str(patient_id))

    if pregnancy_id:

        conditions.append("g.id = ?")

        parameters.append(str(pregnancy_id))

    if fetus_id:

        conditions.append("f.id = ?")

        parameters.append(str(fetus_id))

    if q and q.strip():

        escaped = (
            q.strip()
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )

        term = f"%{escaped}%"

        conditions.append(
            """
            (
                p.full_name LIKE ? ESCAPE '\\'
                OR p.patient_code LIKE ? ESCAPE '\\'
                OR s.study_code LIKE ? ESCAPE '\\'
                OR e.laboratory_name LIKE ? ESCAPE '\\'
            )
            """
        )

        parameters.extend(
            [term, term, term, term]
        )

    where = " WHERE " + " AND ".join(
        conditions
    )

    with database() as con:

        total = con.execute(
            """
            SELECT COUNT(*)

            FROM studies s

            JOIN examination_links e
                ON e.study_id = s.id

            JOIN fetuses f
                ON f.id = e.fetus_id

            JOIN pregnancies g
                ON g.id = f.pregnancy_id

            JOIN patients p
                ON p.id = g.patient_id
            """
            + where,
            parameters,
        ).fetchone()[0]

        rows = con.execute(
            EXAMINATION_SELECT
            + where
            + """
            ORDER BY
                e.examination_date DESC,
                s.created_at DESC,
                s.id
            LIMIT ? OFFSET ?
            """,
            (
                *parameters,
                page_size,
                offset,
            ),
        ).fetchall()

        return {

            "examinations": [
                serialize_examination(row)
                for row in rows
            ],

            "total": total,

            "page_size": page_size,

            "offset": offset,

        }


# =====================================================
# UPDATE EXAMINATION INFORMATION
# =====================================================

def update_examination(
    user,
    examination_id,
    payload,
):

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        record = examination_or_404(
            con,
            user,
            examination_id,
            require_active=True,
        )

        fields = payload.model_fields_set

        examination_date = (
            record["examination_date"]
        )

        laboratory_name = (
            record["laboratory_name"]
        )

        if "examination_date" in fields:

            if payload.examination_date is None:

                raise HTTPException(
                    status_code=422,
                    detail="Examination date is required.",
                )

            examination_date = (
                payload.examination_date.isoformat()
            )

        if "laboratory_name" in fields:

            laboratory_name = (
                payload.laboratory_name
            )

        con.execute(
            """
            UPDATE examination_links
            SET
                examination_date = ?,
                laboratory_name = ?
            WHERE study_id = ?
            """,
            (
                examination_date,
                laboratory_name,
                str(examination_id),
            ),
        )

        con.execute(
            """
            UPDATE studies
            SET updated_at = ?
            WHERE id = ?
            """,
            (
                now(),
                str(examination_id),
            ),
        )

        audit(
            con,
            user,
            "examination.update",
            str(examination_id),
        )

        result = serialize_examination(
            examination_or_404(
                con,
                user,
                examination_id,
            )
        )

        rows = con.execute(
            """
            SELECT *
            FROM examination_images
            WHERE study_id = ?
            ORDER BY created_at DESC, id
            """,
            (str(examination_id),),
        ).fetchall()

        result["images"] = [
            serialize_image(row)
            for row in rows
        ]

        return result


# =====================================================
# ARCHIVE AND RESTORE EXAMINATION
# =====================================================

def change_examination_status(
    user,
    examination_id,
    status,
):

    if status not in (
        "active",
        "archived",
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid examination status.",
        )

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        record = examination_or_404(
            con,
            user,
            examination_id,
        )

        if record["status"] == status:

            return {
                "id": str(examination_id),
                "status": status,
            }

        if (
            status == "active"
            and record["patient_status"] != "active"
        ):

            raise HTTPException(
                status_code=409,
                detail="Restore the patient first.",
            )

        processing = con.execute(
            """
            SELECT id
            FROM examination_images
            WHERE study_id = ?
              AND analysis_status = 'processing'
            LIMIT 1
            """,
            (str(examination_id),),
        ).fetchone()

        if processing:

            raise HTTPException(
                status_code=409,
                detail="Analysis is currently processing.",
            )

        con.execute(
            """
            UPDATE studies
            SET
                status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                now(),
                str(examination_id),
            ),
        )

        action = (
            "examination.archive"
            if status == "archived"
            else "examination.restore"
        )

        audit(
            con,
            user,
            action,
            str(examination_id),
        )

        return {

            "id": str(examination_id),

            "status": status,

        }


# =====================================================
# MEASUREMENT HISTORY
# =====================================================

def measurement_history(
    user,
    patient_id,
    pregnancy_id,
    fetus_id,
):

    with database() as con:

        context = get_fetus_context(
            con,
            user,
            patient_id,
            pregnancy_id,
            fetus_id,
        )

        rows = con.execute(
            """
            SELECT
                s.id AS examination_id,
                s.study_code,

                i.id AS image_id,

                e.examination_date,
                e.laboratory_name,

                g.lmp_date,
                g.estimated_due_date,
                g.dating_method,
                g.dating_confirmed,

                i.hc_mm,
                i.calibration_source,
                i.model_code,

                i.created_at

            FROM examination_images i

            JOIN studies s
                ON s.id = i.study_id

            JOIN examination_links e
                ON e.study_id = s.id

            JOIN fetuses f
                ON f.id = e.fetus_id

            JOIN pregnancies g
                ON g.id = f.pregnancy_id

            JOIN patients p
                ON p.id = g.patient_id

            WHERE p.organization_id = ?
              AND p.id = ?
              AND g.id = ?
              AND f.id = ?
              AND s.status = 'active'
              AND i.analysis_status = 'completed'
              AND i.hc_mm IS NOT NULL
              AND i.hc_mm > 0
              AND i.pixel_size_mm > 0
              AND i.calibration_source IS NOT NULL

            ORDER BY
                e.examination_date ASC,
                i.created_at ASC,
                i.id
            """,
            (
                user.organization_id,
                str(patient_id),
                str(pregnancy_id),
                str(fetus_id),
            ),
        ).fetchall()

        measurements = []

        for row in rows:

            record = dict(row)

            measurements.append({

                "examination_id":
                    record["examination_id"],

                "study_code":
                    record["study_code"],

                "image_id":
                    record["image_id"],

                "examination_date":
                    record["examination_date"],

                "laboratory_name":
                    record["laboratory_name"],

                "gestational_age":
                    examination_gestational_age(record),

                "hc_mm":
                    record["hc_mm"],

                "calibration_source":
                    record["calibration_source"],

                "model_code":
                    record["model_code"],

            })

        latest = (
            measurements[-1]
            if measurements
            else None
        )

        previous = (
            measurements[-2]
            if len(measurements) >= 2
            else None
        )

        difference = None

        # Avoid comparing images from the same
        # examination or different model/scale methods.

        if latest and previous:

            comparable = (
                latest["examination_id"]
                != previous["examination_id"]
                and latest["examination_date"]
                != previous["examination_date"]
                and latest["model_code"] is not None
                and latest["model_code"]
                == previous["model_code"]
                and latest["calibration_source"]
                == previous["calibration_source"]
            )

            if comparable:

                difference = round(
                    latest["hc_mm"]
                    - previous["hc_mm"],
                    2,
                )

        return {

            "patient_id":
                str(patient_id),

            "pregnancy_id":
                str(pregnancy_id),

            "fetus_id":
                str(fetus_id),

            "fetus_label":
                context["fetus_label"],

            "measurement": "HC",

            "unit": "mm",

            "measurements":
                measurements,

            "total_measurements":
                len(measurements),

            "latest_hc_mm":
                latest["hc_mm"]
                if latest else None,

            "previous_hc_mm":
                previous["hc_mm"]
                if previous else None,

            "difference_mm":
                difference,

        }
