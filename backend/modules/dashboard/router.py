from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from backend.middleware.authentication import (
    get_current_user,
)

from backend.schemas.auth_schema import UserResponse

from .repository import get_overview


router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
)


@router.get("/overview")
def dashboard_overview(
    days: int = Query(7, ge=1, le=30),
    user: UserResponse = Depends(get_current_user),
):

    if user.role not in {"admin", "clinician"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to patient management.",
        )

    return get_overview(
        organization_id=user.organization_id,
        days=days,
    )