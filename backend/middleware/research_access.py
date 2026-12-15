import os
from fastapi import Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.models.organization import Organization
from backend.schemas.auth_schema import UserResponse
from backend.middleware.authentication import get_current_user

def require_research_user(user: UserResponse=Depends(get_current_user), db: Session=Depends(get_db)):
    if os.getenv("FM_RESEARCH_MODE", "false").lower() != "true":
        raise HTTPException(403, "Research workspace disabled")
    if user.role not in {"admin", "researcher"}:
        raise HTTPException(403, "Research access required")
    if db.scalar(select(func.count()).select_from(Organization)) != 1:
        raise HTTPException(403, "Legacy research records require a single organization")
    return user
