from fastapi import HTTPException, Request

from backend.config.security import security_config


def verify_request_origin(request: Request):

    protected_methods = {
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
    }

    if request.method not in protected_methods:
        return

    origin = request.headers.get("origin")

    if origin not in security_config.ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Request origin is not authorized.",
        )