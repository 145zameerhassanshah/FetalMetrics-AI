from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.config.security import security_config as cfg
from backend.schemas.auth_schema import LoginRequest, UserResponse
from backend.services.auth_service import authenticate, logout
from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
from backend.middleware.rate_limiter import check_login_limit

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

@router.post("/login", response_model=UserResponse, dependencies=[Depends(verify_request_origin)])
def login(payload: LoginRequest, request: Request, response: Response, db: Session=Depends(get_db)):
    check_login_limit(request, payload.email.strip().lower())
    # Invalidate any existing session before creating a new one.
    logout(db, request.cookies.get(cfg.COOKIE_NAME))
    token, user = authenticate(db, payload)
    response.set_cookie(cfg.COOKIE_NAME, token, httponly=True, secure=cfg.SECURE_COOKIE,
        samesite="strict", path="/", max_age=cfg.SESSION_SECONDS)
    response.headers["Cache-Control"]="no-store"
    return user

@router.get("/me", response_model=UserResponse)
def me(response: Response, user: UserResponse=Depends(get_current_user)):
    response.headers["Cache-Control"]="no-store"
    return user

@router.post("/logout", dependencies=[Depends(verify_request_origin)])
def sign_out(request: Request, response: Response, db: Session=Depends(get_db)):
    logout(db, request.cookies.get(cfg.COOKIE_NAME))
    response.delete_cookie(cfg.COOKIE_NAME, path="/", secure=cfg.SECURE_COOKIE, httponly=True, samesite="strict")
    return {"status":"signed_out"}
