"""Patient module: access."""
from backend.middleware.authentication import get_current_user
from fastapi import Depends
from fastapi import HTTPException

def actor(user=Depends(get_current_user)):

    if user.role not in ("admin", "clinician"):

        raise HTTPException(
            status_code=403,
            detail="Patient access is restricted.",
        )

    return user


def require_clinician(user):

    if user.role != "clinician":

        raise HTTPException(
            status_code=403,
            detail="This action requires a clinician.",
        )
