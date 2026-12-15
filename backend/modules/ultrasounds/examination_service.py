import asyncio
import base64
import json
import logging
import math
import time

from io import BytesIO
from typing import Awaitable, Callable

from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers
from starlette.concurrency import run_in_threadpool

from backend.database.sqlite import database
from backend.ai.calibration import resolve_scale
from backend.ai.clinical_input.dicom_reader import decode_dicom
from backend.ai.ruler_calibration import resolve_ruler

from .repository import now

from .examination_repository import (
    require_access,
    image_or_404,
    serialize_image,
    audit,
)

from .examination_storage import (
    read_image_for_analysis,
    save_overlay,
    remove_storage_file,
    normalize_uuid,
)


logger = logging.getLogger(__name__)


# Only one patient-linked inference operation
# runs at a time within this backend process.

INFERENCE_LOCK = asyncio.Lock()


# Existing automatic calibration is based
# on matching supported HC18 dataset images.

CALIBRATION_SOURCE = "HC18_REFERENCE"


# =====================================================
# NUMERIC VALIDATION
# =====================================================

def positive_number(value):

    if value is None or isinstance(value, bool):
        return None

    try:

        number = float(value)

    except (TypeError, ValueError, OverflowError):

        return None

    if not math.isfinite(number):
        return None

    if number <= 0:
        return None

    return number


# =====================================================
# RESPONSE FORMAT
# =====================================================

def analysis_response(
    examination_id,
    record,
    message,
):

    return {

        "examination_id":
            str(examination_id),

        "image":
            serialize_image(record),

        "message":
            message,

    }


# =====================================================
# BEGIN ANALYSIS
# =====================================================

def begin_analysis(
    user,
    examination_id,
    image_id,
    ruler=None,
):

    require_access(user)

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        record = image_or_404(
            con,
            user,
            examination_id,
            image_id,
            require_active=True,
        )

        status = record["analysis_status"]
        if ruler is not None and record["mime_type"] == "application/dicom":
            raise HTTPException(422, "DICOM requires supported spatial metadata in this research version.")
        ruler_result = resolve_ruler(ruler, record, user) if ruler is not None else None

        if status == "processing":

            raise HTTPException(
                status_code=409,
                detail="Analysis is already processing.",
            )

        if status == "completed":

            return record, False, None

        con.execute(
            """
            UPDATE examination_images

            SET
                analysis_status = 'processing',
                analysis_message = 'Analysis in progress.',
                updated_at = MAX(updated_at + 1, ?)

            WHERE id = ?
              AND study_id = ?
            """,
            (
                int(time.time()),
                image_id,
                examination_id,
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
                examination_id,
            ),
        )

        if ruler_result is not None:
            audit(con, user, "examination.ruler_confirmed", examination_id)

        audit(
            con,
            user,
            "examination.analysis_started",
            examination_id,
        )

        updated = image_or_404(
            con,
            user,
            examination_id,
            image_id,
        )

        return updated, True, ruler_result


# =====================================================
# AUTOMATIC MEASUREMENT SCALE
# =====================================================

def resolve_measurement_scale(content):

    try:

        value = resolve_scale(content)

    except HTTPException as exc:

        # The existing resolver rejects images
        # for which a reliable scale is unavailable.

        if exc.status_code in (400, 404, 422):

            return None

        raise

    if value is None:

        return None

    scale = positive_number(value)

    if scale is None:

        return None

    return {

        "pixel_size_mm": scale,

        "source": CALIBRATION_SOURCE,

    }


# =====================================================
# PREPARE INFERENCE RESULT
# =====================================================

def prepare_result(result):

    if not isinstance(result, dict):

        raise ValueError(
            "Invalid inference response."
        )

    hc_mm = positive_number(
        result.get("hc_mm")
    )

    model_code = result.get("model")

    if model_code is not None:

        model_code = str(
            model_code
        ).strip()[:40] or None

    compact_result = {

        key: value

        for key, value in result.items()

        if key != "overlay_base64"

    }

    # Reject NaN, infinity and invalid JSON values.

    result_json = json.dumps(
        compact_result,
        ensure_ascii=False,
        allow_nan=False,
    )

    return {

        "hc_mm": hc_mm,

        "model_code": model_code,

        "result_json": result_json,

        "overlay_base64":
            result.get("overlay_base64"),

        "result_status":
            result.get("status"),

    }


# =====================================================
# SAVE ANALYSIS OUTCOME
# =====================================================

def finish_analysis(
    user,
    examination_id,
    image_id,
    status,
    message,
    pixel_size_mm=None,
    calibration_source=None,
    hc_mm=None,
    model_code=None,
    result_json=None,
    overlay_key=None,
):

    if status not in (
        "completed",
        "scale_unavailable",
        "failed",
    ):

        raise ValueError(
            "Invalid final analysis status."
        )

    if status == "completed":

        if (
            positive_number(hc_mm) is None
            or positive_number(pixel_size_mm) is None
            or not calibration_source
        ):

            raise ValueError(
                "Completed analysis requires a valid measurement."
            )

    else:

        hc_mm = None

    if status == "scale_unavailable":

        pixel_size_mm = None
        calibration_source = None
        model_code = None
        result_json = None
        overlay_key = None

    previous_overlay = None

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        record = image_or_404(
            con,
            user,
            examination_id,
            image_id,
        )

        if record["analysis_status"] != "processing":

            raise HTTPException(
                status_code=409,
                detail="Analysis state has changed.",
            )

        previous_overlay = record["overlay_key"]

        con.execute(
            """
            UPDATE examination_images

            SET
                analysis_status = ?,
                analysis_message = ?,
                pixel_size_mm = ?,
                calibration_source = ?,
                hc_mm = ?,
                model_code = ?,
                result_json = ?,
                overlay_key = ?,
                updated_at = MAX(updated_at + 1, ?)

            WHERE id = ?
              AND study_id = ?
              AND analysis_status = 'processing'
            """,
            (
                status,
                str(message)[:500],
                pixel_size_mm,
                calibration_source,
                hc_mm,
                model_code,
                result_json,
                overlay_key,
                int(time.time()),
                image_id,
                examination_id,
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
                examination_id,
            ),
        )

        audit(
            con,
            user,
            f"examination.analysis_{status}",
            examination_id,
        )

        updated = image_or_404(
            con,
            user,
            examination_id,
            image_id,
        )

        response = analysis_response(
            examination_id,
            updated,
            message,
        )

    # Clean up the previous overlay only after
    # the new database state has been committed.

    if (
        previous_overlay
        and previous_overlay != overlay_key
    ):

        try:

            remove_storage_file(
                previous_overlay
            )

        except Exception:

            logger.warning(
                "Previous examination overlay cleanup failed."
            )

    return response


# =====================================================
# FAILURE HANDLING
# =====================================================

def fail_analysis(
    user,
    examination_id,
    image_id,
    message="Unable to complete ultrasound analysis.",
):

    return finish_analysis(

        user,

        examination_id,

        image_id,

        status="failed",

        message=message,

    )


def cleanup_overlay(overlay_key):

    if not overlay_key:
        return

    try:

        remove_storage_file(
            overlay_key
        )

    except Exception:

        logger.warning(
            "Examination overlay cleanup failed."
        )


# =====================================================
# MAIN AUTOMATIC ANALYSIS SERVICE
# =====================================================

async def analyze_examination_image(
    user,
    examination_id,
    image_id,
    inference: Callable[..., Awaitable[dict]],
    ruler=None,
):

    require_access(user)

    examination_id = normalize_uuid(
        examination_id
    )

    image_id = normalize_uuid(
        image_id
    )

    async with INFERENCE_LOCK:

        record, started, ruler_result = await run_in_threadpool(

            begin_analysis,

            user,

            examination_id,

            image_id,
            ruler,
        )

        if not started:

            return analysis_response(

                examination_id,

                record,

                "Analysis already completed.",

            )

        overlay_key = None

        try:

            # Read the saved original image
            # and verify its SHA-256 hash.

            content, original = await run_in_threadpool(

                read_image_for_analysis,

                user,

                examination_id,

                image_id,

            )

            # Resolve calibration automatically.

            inference_content = content
            inference_mime = original["mime_type"]
            if inference_mime == "application/dicom":
                decoded = await run_in_threadpool(decode_dicom, content)
                calibration = decoded.calibration
                inference_content = decoded.png
                inference_mime = "image/png"
            else:
                calibration = await run_in_threadpool(resolve_measurement_scale, content)

            if calibration is None and ruler_result is not None:
                calibration = ruler_result

            if calibration is None:

                return await run_in_threadpool(

                    finish_analysis,

                    user,

                    examination_id,

                    image_id,

                    status="scale_unavailable",

                    message=(
                        "Measurement scale could not be verified. "
                        "The original ultrasound has been saved."
                    ),

                )

            pixel_size_mm = calibration[
                "pixel_size_mm"
            ]

            calibration_source = calibration[
                "source"
            ]

            # Rebuild UploadFile because the original
            # HTTP upload was already saved and closed.

            inference_file = UploadFile(

                file=BytesIO(inference_content),

                filename=(
                    "dicom_inference.png"
                    if original["mime_type"] == "application/dicom"
                    else original["original_filename"]
                ),

                headers=Headers({

                    "content-type":
                        inference_mime,

                }),

                size=len(inference_content),

            )

            try:

                result = await inference(

                    file=inference_file,

                    pixel_size_mm=pixel_size_mm,

                )

            finally:

                await inference_file.close()

            if calibration.get("details") is not None:
                result = {**result, "calibration_details": calibration["details"]}

            if original["mime_type"] == "application/dicom":
                result = {**result, "clinical_use": False, "reference_error_band": None,
                          "source_image_sha256": decoded.source_sha256, "anatomy_verified": False}

            prepared = prepare_result(
                result
            )

            hc_mm = prepared["hc_mm"]

            # Do not infer a successful measurement
            # solely from the presence of an HC value.
            # Confirm the exact success status used
            # by the existing inference implementation.

            result_status = str(
                prepared["result_status"] or ""
            ).strip().lower()

            successful = (
                result_status == "experimental_result"
                and hc_mm is not None
            )

            if not successful:

                return await run_in_threadpool(

                    finish_analysis,

                    user,

                    examination_id,

                    image_id,

                    status="failed",

                    message=(
                        "A usable head circumference "
                        "measurement could not be generated."
                    ),

                    pixel_size_mm=pixel_size_mm,

                    calibration_source=calibration_source,

                    model_code=prepared[
                        "model_code"
                    ],

                    result_json=prepared[
                        "result_json"
                    ],

                )

            # Save generated segmentation overlay.

            overlay_encoded = prepared[
                "overlay_base64"
            ]

            if overlay_encoded:

                overlay_bytes = base64.b64decode(

                    overlay_encoded,

                    validate=True,

                )

                overlay_key = await run_in_threadpool(

                    save_overlay,

                    examination_id,

                    image_id,

                    overlay_bytes,

                )

            # Commit successful analysis.

            response = await run_in_threadpool(

                finish_analysis,

                user,

                examination_id,

                image_id,

                status="completed",

                message="Measurement generated. Review required.",

                pixel_size_mm=pixel_size_mm,

                calibration_source=calibration_source,

                hc_mm=hc_mm,

                model_code=prepared[
                    "model_code"
                ],

                result_json=prepared[
                    "result_json"
                ],

                overlay_key=overlay_key,

            )

            return response

        except asyncio.CancelledError:

            await run_in_threadpool(
                cleanup_overlay,
                overlay_key,
            )

            try:

                await run_in_threadpool(

                    fail_analysis,

                    user,

                    examination_id,

                    image_id,

                    "Analysis interrupted. Please retry.",

                )

            except Exception:

                logger.exception(
                    "Unable to update interrupted analysis."
                )

            raise

        except Exception:

            logger.exception(
                "Examination analysis failed."
            )

            await run_in_threadpool(

                cleanup_overlay,

                overlay_key,

            )

            return await run_in_threadpool(

                fail_analysis,

                user,

                examination_id,

                image_id,

            )


# =====================================================
# AUTOMATIC UPLOAD AND ANALYSIS
# =====================================================

async def upload_and_analyze(
    user,
    examination_id,
    file: UploadFile,
    inference: Callable[..., Awaitable[dict]],
):

    from .examination_storage import (
        upload_examination_image,
    )

    uploaded = await upload_examination_image(

        user,

        examination_id,

        file,

    )

    image_id = uploaded[
        "image"
    ]["id"]

    return await analyze_examination_image(

        user,

        examination_id,

        image_id,

        inference,

    )
