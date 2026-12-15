from fastapi import (
    APIRouter,
    Depends,
    File,
    UploadFile,
    Request,
    Response,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
from backend.middleware.rate_limiter import check_login_limit
from backend.config.security import security_config
from backend.schemas.auth_schema import UserResponse

from .schemas import ProfileUpdate, PasswordChange
from . import service


router = APIRouter(
    prefix="/api/v1/profile",
    tags=["Profile"],
    dependencies=[Depends(verify_request_origin)],
)


# Get current profile
@router.get("/me", response_model=UserResponse)
def get_profile(
    response: Response,
    user: UserResponse = Depends(get_current_user),
):
    response.headers["Cache-Control"] = "no-store"
    return user


# Update personal information
@router.patch("/me", response_model=UserResponse)
def edit_profile(
    payload: ProfileUpdate,
    user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.update_profile(
        db=db,
        user_id=user.id,
        payload=payload,
    )


# Change account password
@router.post("/password")
def update_password(
    payload: PasswordChange,
    request: Request,
    response: Response,
    user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_login_limit(request, user.email)

    service.change_password(
        db=db,
        user_id=user.id,
        payload=payload,
    )

    response.delete_cookie(
        security_config.COOKIE_NAME,
        path="/",
        httponly=True,
        secure=security_config.SECURE_COOKIE,
        samesite="strict",
    )

    return {
        "message": "Password updated. Please sign in again."
    }


# Upload profile photo
@router.post("/photo", response_model=UserResponse)
def upload_photo(
    file: UploadFile = File(...),
    user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = file.file.read(
        service.MAX_PHOTO_SIZE + 1
    )

    return service.save_profile_photo(
        db=db,
        user_id=user.id,
        content=content,
    )


# Retrieve profile photo
@router.get("/photo")
def get_profile_photo(
    user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path = service.get_photo_path(
        db=db,
        user_id=user.id,
    )

    return FileResponse(
        path,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
