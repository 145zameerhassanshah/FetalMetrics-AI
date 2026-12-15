from fastapi import Depends, Request
from sqlalchemy.orm import Session

from backend.config.security import security_config

from backend.database.session import get_db

from backend.services.session_service import (
    resolve_session,
)

from backend.schemas.auth_schema import UserResponse


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> UserResponse:

    token = request.cookies.get(
        security_config.COOKIE_NAME
    )

    passive = request.method == "GET" and request.url.path in {"/api/v1/auth/me", "/api/v1/notifications"}
    user = resolve_session(db, token, touch=not passive)
    from backend.modules.access.policy import effective, enforce
    user.permissions = sorted(effective(user))
    enforce(request, user)
    return user