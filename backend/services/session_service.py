import time

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.repositories import session_repository

from backend.schemas.auth_schema import UserResponse

from backend.utils.tokens import (
    generate_session_token,
    hash_session_token,
)


def build_user_response(
    user,
    organization,
) -> UserResponse:

    return UserResponse(
        id=user.id,
        organization_id=user.organization_id,
        organization_name=organization.name,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        professional_title=user.professional_title,
        phone=user.phone,
        profile_photo=user.profile_photo,
    )


def issue_session(
    db: Session,
    user_id: str,
    now: int,
) -> str:

    raw_token = generate_session_token()

    session_repository.create_session(
        db=db,
        user_id=user_id,
        token_hash=hash_session_token(raw_token),
        now=now,
    )

    return raw_token


def resolve_session(
    db: Session,
    raw_token: str | None,
    touch: bool = True,
) -> UserResponse:

    if not raw_token or len(raw_token) > 128:

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    now = int(time.time())

    hashed_token = hash_session_token(raw_token)

    result = session_repository.find_active_session(
        db,
        hashed_token,
        now,
    )

    if result is None:

        raise HTTPException(
            status_code=401,
            detail="Session expired or invalid.",
        )

    session, user, organization = result

    response = build_user_response(
        user,
        organization,
    )

    if not touch:
        db.commit()
        return response

    updated = session_repository.touch_session(
        db,
        hashed_token,
        now,
    )

    if not updated:

        db.rollback()

        raise HTTPException(
            status_code=401,
            detail="Session no longer active.",
        )

    db.commit()

    return response