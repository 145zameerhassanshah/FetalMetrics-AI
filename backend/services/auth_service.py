import time

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.repositories import (
    user_repository,
    session_repository,
    audit_repository,
)

from backend.services import session_service

from backend.schemas.auth_schema import LoginRequest

from backend.utils.password import verify_password

from backend.utils.tokens import hash_session_token


DUMMY_PASSWORD_HASH = (
    "scrypt:32768:8:3:"
    + ("00" * 16)
    + ":"
    + ("00" * 32)
)


def authenticate(
    db: Session,
    payload: LoginRequest,
):

    result = user_repository.find_active_account(
        db,
        payload.email,
    )

    stored_hash = (
        result[0].password_hash
        if result is not None
        else DUMMY_PASSWORD_HASH
    )

    valid_password = verify_password(
        payload.password,
        stored_hash,
    )

    if result is None or not valid_password:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    user, organization = result

    now = int(time.time())

    user_repository.update_last_login(
        user,
        now,
    )

    raw_token = session_service.issue_session(
        db=db,
        user_id=user.id,
        now=now,
    )

    audit_repository.create_audit_log(
        db=db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
    )

    response = session_service.build_user_response(
        user,
        organization,
    )

    db.commit()

    return raw_token, response


def logout(
    db: Session,
    raw_token: str | None,
):

    if not raw_token or len(raw_token) > 128:
        return

    now = int(time.time())

    hashed_token = hash_session_token(raw_token)

    result = session_repository.find_active_session(
        db,
        hashed_token,
        now,
    )

    revoked = session_repository.revoke_session(
        db,
        hashed_token,
        now,
    )

    if result is not None and revoked:

        session, user, organization = result

        audit_repository.create_audit_log(
            db=db,
            organization_id=user.organization_id,
            user_id=user.id,
            action="auth.logout",
            resource_type="user",
            resource_id=user.id,
        )

    db.commit()