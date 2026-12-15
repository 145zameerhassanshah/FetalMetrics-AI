import time
import uuid
import re

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from backend.config.app import ROOT_DIR
from backend.models.user import User
from backend.models.session import UserSession
from backend.models.organization import Organization

from backend.services.session_service import (
    build_user_response,
)
from backend.repositories.audit_repository import (
    create_audit_log,
)
from backend.utils.password import (
    hash_password,
    verify_password,
)

from .schemas import ProfileUpdate, PasswordChange


PHOTO_DIR = ROOT_DIR / "data" / "profile_photos"
MAX_PHOTO_SIZE = 2 * 1024 * 1024


def get_account(db: Session, user_id: str):
    user = db.get(User, user_id)

    if user is None or not user.active:
        raise HTTPException(401, "Account unavailable.")

    organization = db.get(
        Organization, user.organization_id
    )

    if organization is None or not organization.active:
        raise HTTPException(401, "Account unavailable.")

    return user, organization


def record_activity(db, user, action):
    create_audit_log(
        db=db,
        organization_id=user.organization_id,
        user_id=user.id,
        action=action,
        resource_type="user",
        resource_id=user.id,
    )


def update_profile(
    db: Session,
    user_id: str,
    payload: ProfileUpdate,
):
    user, organization = get_account(db, user_id)

    user.full_name = payload.full_name
    user.professional_title = (
        payload.professional_title or None
    )
    user.phone = payload.phone or None

    record_activity(db, user, "profile.updated")
    db.commit()

    return build_user_response(user, organization)


def change_password(
    db: Session,
    user_id: str,
    payload: PasswordChange,
):
    user, _ = get_account(db, user_id)

    if not verify_password(
        payload.current_password,
        user.password_hash,
    ):
        raise HTTPException(
            400, "Current password is incorrect."
        )

    if payload.current_password == payload.new_password:
        raise HTTPException(
            400, "Choose a different password."
        )

    try:
        user.password_hash = hash_password(
            payload.new_password
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    db.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=int(time.time()))
    )

    record_activity(db, user, "password.changed")
    db.commit()


def save_profile_photo(
    db: Session,
    user_id: str,
    content: bytes,
):
    if not content or len(content) > MAX_PHOTO_SIZE:
        raise HTTPException(
            400, "Photo must be smaller than 2 MB."
        )

    user, organization = get_account(db, user_id)

    try:
        with Image.open(BytesIO(content)) as source:

            if source.format not in {"JPEG", "PNG"}:
                raise HTTPException(
                    400, "Upload a JPG or PNG photo."
                )

            if source.width * source.height > 16000000:
                raise HTTPException(
                    400, "Image dimensions are too large."
                )

            image = ImageOps.exif_transpose(
                source
            ).convert("RGB")

            image = ImageOps.fit(image, (512, 512))

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ):
        raise HTTPException(400, "Invalid image.")

    PHOTO_DIR.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.jpg"
    destination = PHOTO_DIR / filename

    old_photo = user.profile_photo

    try:
        image.save(destination, "JPEG", quality=88)

        user.profile_photo = filename

        record_activity(
            db, user, "profile.photo_updated"
        )

        db.commit()

    except Exception:
        destination.unlink(missing_ok=True)
        db.rollback()
        raise

    if old_photo and re.fullmatch(
        r"[a-f0-9]{32}\.jpg", old_photo
    ):
        try:
            (PHOTO_DIR / old_photo).unlink(
                missing_ok=True
            )
        except OSError:
            pass

    return build_user_response(user, organization)


def get_photo_path(db: Session, user_id: str):
    user, _ = get_account(db, user_id)

    filename = user.profile_photo

    if not filename or not re.fullmatch(
        r"[a-f0-9]{32}\.jpg", filename
    ):
        raise HTTPException(404, "Photo not found.")

    path = PHOTO_DIR / filename

    if not path.is_file():
        raise HTTPException(404, "Photo not found.")

    return path
