import hashlib
import re
import time
import uuid
import warnings

from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from backend.config.app import ROOT_DIR
from backend.ai.clinical_input.dicom_reader import decode_dicom, is_dicom
from backend.database.sqlite import database

from .repository import now

from .examination_repository import (
    examination_or_404,
    image_or_404,
    serialize_image,
    require_access,
    audit,
)


# =====================================================
# STORAGE CONFIGURATION
# =====================================================

STORAGE_ROOT = (
    ROOT_DIR / "data" / "examination_storage"
).resolve()

MAX_UPLOAD_SIZE = 10 * 1024 * 1024

MAX_IMAGE_PIXELS = 20_000_000

MAX_IMAGE_DIMENSION = 8192

MIN_IMAGE_DIMENSION = 64


SUPPORTED_FORMATS = {

    "PNG": {
        "mime_type": "image/png",
        "extension": ".png",
    },

    "JPEG": {
        "mime_type": "image/jpeg",
        "extension": ".jpg",
    },

}


# =====================================================
# STORAGE INITIALIZATION
# =====================================================

def initialize_storage():

    STORAGE_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    return STORAGE_ROOT


# =====================================================
# FILE NAME VALIDATION
# =====================================================

def safe_filename(filename):

    name = str(
        filename or "ultrasound"
    )

    name = name.replace("\\", "/")

    name = name.rsplit("/", 1)[-1]

    name = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        name,
    )

    name = name.strip("._")

    return name[:200] or "ultrasound"


# =====================================================
# IDENTIFIER VALIDATION
# =====================================================

def normalize_uuid(value):

    try:

        return str(
            uuid.UUID(str(value))
        )

    except (ValueError, TypeError, AttributeError):

        raise HTTPException(
            status_code=404,
            detail="Record not found.",
        )


# =====================================================
# SECURE FILE PATH RESOLUTION
# =====================================================

def resolve_storage_path(storage_key):

    if not storage_key:

        raise HTTPException(
            status_code=404,
            detail="Image not available.",
        )

    relative_path = Path(
        str(storage_key)
    )

    if relative_path.is_absolute():

        raise HTTPException(
            status_code=404,
            detail="Invalid storage path.",
        )

    if ".." in relative_path.parts:

        raise HTTPException(
            status_code=404,
            detail="Invalid storage path.",
        )

    root = STORAGE_ROOT.resolve()

    path = (
        root / relative_path
    ).resolve()

    if (
        path == root
        or not path.is_relative_to(root)
    ):

        raise HTTPException(
            status_code=404,
            detail="Invalid storage path.",
        )

    return path


# =====================================================
# GENERATE STORAGE KEY
# =====================================================

def generate_storage_key(
    examination_id,
    image_id,
    extension,
):

    examination_id = normalize_uuid(
        examination_id
    )

    image_id = normalize_uuid(
        image_id
    )

    if extension not in (
        ".png",
        ".jpg",
        ".dcm",
    ):

        raise ValueError(
            "Unsupported file extension."
        )

    return (
        f"{examination_id}/"
        f"{image_id}{extension}"
    )


# =====================================================
# IMAGE VALIDATION
# =====================================================

def validate_image(content):
    if is_dicom(content):
        decoded = decode_dicom(content)
        return {"format":"DICOM", "mime_type":"application/dicom", "extension":".dcm",
                "image_width":decoded.width, "image_height":decoded.height,
                "file_size":len(content), "sha256":decoded.source_sha256}

    if not content:

        raise HTTPException(
            status_code=422,
            detail="The selected image is empty.",
        )

    if len(content) > MAX_UPLOAD_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Image size must not exceed 10 MB.",
        )

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning,
            )

            with Image.open(
                BytesIO(content)
            ) as image:

                image_format = image.format

                if image_format not in SUPPORTED_FORMATS:

                    raise HTTPException(
                        status_code=415,
                        detail="Select a PNG or JPEG image.",
                    )

                width, height = image.size

                if (
                    width < MIN_IMAGE_DIMENSION
                    or height < MIN_IMAGE_DIMENSION
                ):

                    raise HTTPException(
                        status_code=422,
                        detail="Image resolution is too small.",
                    )

                if (
                    width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_IMAGE_PIXELS
                ):

                    raise HTTPException(
                        status_code=422,
                        detail="Image resolution exceeds the supported limit.",
                    )

                if getattr(
                    image,
                    "n_frames",
                    1,
                ) != 1:

                    raise HTTPException(
                        status_code=415,
                        detail="Select a single-frame ultrasound image.",
                    )

                image.verify()

            # Reopen and fully decode the image.
            # verify() alone does not decode all pixels.

            with Image.open(
                BytesIO(content)
            ) as image:

                image.load()

    except HTTPException:

        raise

    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):

        raise HTTPException(
            status_code=422,
            detail="Image resolution exceeds the supported limit.",
        )

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid or corrupted ultrasound image.",
        )

    image_info = SUPPORTED_FORMATS[
        image_format
    ]

    return {

        "format": image_format,

        "mime_type":
            image_info["mime_type"],

        "extension":
            image_info["extension"],

        "image_width":
            width,

        "image_height":
            height,

        "file_size":
            len(content),

        "sha256":
            hashlib.sha256(
                content
            ).hexdigest(),

    }


# =====================================================
# READ UPLOADED FILE
# =====================================================

async def read_uploaded_image(
    file: UploadFile,
):

    try:

        content = await file.read(
            MAX_UPLOAD_SIZE + 1
        )

    finally:

        await file.close()

    metadata = await run_in_threadpool(
        validate_image,
        content,
    )

    return content, metadata


# =====================================================
# WRITE FILE WITHOUT OVERWRITING
# =====================================================

def write_storage_file(
    storage_key,
    content,
):

    initialize_storage()

    destination = resolve_storage_path(
        storage_key
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    created = False

    try:

        with destination.open("xb") as handle:

            created = True

            handle.write(content)

    except FileExistsError:

        raise HTTPException(
            status_code=409,
            detail="An image with this storage key already exists.",
        )

    except OSError as exc:

        if created:

            destination.unlink(
                missing_ok=True
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to save the ultrasound image.",
        ) from exc

    return destination


# =====================================================
# REMOVE STORAGE FILE
# =====================================================

def remove_storage_file(storage_key):

    if not storage_key:
        return

    path = resolve_storage_path(
        storage_key
    )

    path.unlink(
        missing_ok=True
    )


# =====================================================
# REGISTER ULTRASOUND IMAGE
# =====================================================

def register_image(
    user,
    examination_id,
    filename,
    content,
    metadata,
):

    require_access(user)

    examination_id = normalize_uuid(
        examination_id
    )

    image_id = str(
        uuid.uuid4()
    )

    timestamp = int(
        time.time()
    )

    storage_key = generate_storage_key(

        examination_id,

        image_id,

        metadata["extension"],

    )

    saved_path = None

    try:

        with database() as con:

            con.execute(
                "BEGIN IMMEDIATE"
            )

            examination_or_404(
                con,
                user,
                examination_id,
                require_active=True,
            )

            # Prevent identical image uploads
            # within the same examination.

            existing = con.execute(
                """
                SELECT *
                FROM examination_images
                WHERE study_id = ?
                  AND sha256 = ?
                """,
                (
                    examination_id,
                    metadata["sha256"],
                ),
            ).fetchone()

            if existing:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "This image has already been "
                        "uploaded to the examination."
                    ),
                )

            saved_path = write_storage_file(
                storage_key,
                content,
            )

            con.execute(
                """
                INSERT INTO examination_images (
                    id,
                    study_id,
                    original_filename,
                    storage_key,
                    overlay_key,
                    mime_type,
                    file_size,
                    image_width,
                    image_height,
                    sha256,
                    analysis_status,
                    calibration_source,
                    pixel_size_mm,
                    hc_mm,
                    model_code,
                    result_json,
                    analysis_message,
                    created_by,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?,
                    NULL,
                    ?, ?, ?, ?, ?,
                    'pending',
                    NULL, NULL, NULL,
                    NULL, NULL, NULL,
                    ?, ?, ?
                )
                """,
                (
                    image_id,
                    examination_id,
                    safe_filename(filename),
                    storage_key,
                    metadata["mime_type"],
                    metadata["file_size"],
                    metadata["image_width"],
                    metadata["image_height"],
                    metadata["sha256"],
                    user.id,
                    timestamp,
                    timestamp,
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
                "examination.image_uploaded",
                examination_id,
            )

            row = image_or_404(
                con,
                user,
                examination_id,
                image_id,
            )

            result = serialize_image(
                row
            )

        return result

    except Exception:

        if saved_path is not None:

            saved_path.unlink(
                missing_ok=True
            )

        raise


# =====================================================
# MAIN UPLOAD FUNCTION
# =====================================================

async def upload_examination_image(
    user,
    examination_id,
    file: UploadFile,
):

    require_access(user)

    examination_id = normalize_uuid(
        examination_id
    )

    # Verify record ownership before reading
    # or decoding uploaded content.

    with database() as con:

        examination_or_404(
            con,
            user,
            examination_id,
            require_active=True,
        )

    filename = file.filename

    content, metadata = (
        await read_uploaded_image(file)
    )

    result = await run_in_threadpool(

        register_image,

        user,

        examination_id,

        filename,

        content,

        metadata,

    )

    return {

        "examination_id":
            examination_id,

        "image":
            result,

        "message":
            "Ultrasound image uploaded.",

    }


# =====================================================
# PROTECTED IMAGE ACCESS
# =====================================================

def get_image_file(
    user,
    examination_id,
    image_id,
    overlay=False,
):

    examination_id = normalize_uuid(
        examination_id
    )

    image_id = normalize_uuid(
        image_id
    )

    with database() as con:

        record = image_or_404(
            con,
            user,
            examination_id,
            image_id,
        )

        storage_key = (

            record["overlay_key"]

            if overlay

            else record["storage_key"]

        )

        path = resolve_storage_path(
            storage_key
        )

        expected_folder = (
            STORAGE_ROOT / examination_id
        ).resolve()

        if path.parent != expected_folder:

            raise HTTPException(
                status_code=404,
                detail="Image not available.",
            )

        if not path.is_file():

            raise HTTPException(
                status_code=404,
                detail="Image file not found.",
            )

        audit(
            con,
            user,
            (
                "examination.overlay_view"
                if overlay
                else "examination.image_view"
            ),
            examination_id,
        )

        if not overlay and record["mime_type"] == "application/dicom":
            with path.open("rb") as handle:
                content = handle.read(MAX_UPLOAD_SIZE + 1)
            if hashlib.sha256(content).hexdigest() != record["sha256"]:
                raise HTTPException(409, "Image integrity verification failed.")
            decoded = decode_dicom(content)
            return {"content":decoded.png, "mime_type":"image/png"}

        return {

            "path":
                path,

            "mime_type":
                "image/png"
                if overlay
                else record["mime_type"],

            "filename":
                f"{image_id}_overlay.png"
                if overlay
                else f"{image_id}{path.suffix}",

        }


# =====================================================
# READ IMAGE FOR AI ANALYSIS
# =====================================================

def read_image_for_analysis(
    user,
    examination_id,
    image_id,
):

    require_access(user)

    with database() as con:

        record = image_or_404(
            con,
            user,
            examination_id,
            image_id,
            require_active=True,
        )

    path = resolve_storage_path(
        record["storage_key"]
    )

    expected_folder = (
        STORAGE_ROOT /
        normalize_uuid(examination_id)
    ).resolve()

    if path.parent != expected_folder:

        raise HTTPException(
            status_code=404,
            detail="Ultrasound image not found.",
        )

    if not path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Ultrasound image not found.",
        )

    with path.open("rb") as handle:

        content = handle.read(
            MAX_UPLOAD_SIZE + 1
        )

    metadata = validate_image(
        content
    )

    if (
        metadata["sha256"]
        != record["sha256"]
    ):

        raise HTTPException(
            status_code=409,
            detail="Image integrity verification failed.",
        )

    return content, record


# =====================================================
# SAVE AI GENERATED OVERLAY
# =====================================================

def save_overlay(
    examination_id,
    image_id,
    content,
):

    examination_id = normalize_uuid(
        examination_id
    )

    image_id = normalize_uuid(
        image_id
    )

    metadata = validate_image(
        content
    )

    if metadata["format"] != "PNG":

        raise HTTPException(
            status_code=422,
            detail="Analysis overlay must be a PNG image.",
        )

    overlay_id = uuid.uuid4().hex

    storage_key = (
        f"{examination_id}/"
        f"{image_id}_{overlay_id}_overlay.png"
    )

    write_storage_file(
        storage_key,
        content,
    )

    return storage_key
