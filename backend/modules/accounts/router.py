from fastapi import APIRouter, Depends, Request, Response
from backend.middleware.csrf import verify_request_origin
from backend.middleware.rate_limiter import check_login_limit
from backend.config.security import security_config
from .schemas import SetupRequest, RecoveryRequest
from .service import setup_available, register_first_workspace, reset_password

router = APIRouter(prefix='/api/v1/auth',tags=['Account setup and recovery'],dependencies=[Depends(verify_request_origin)])

@router.get('/setup-status')
def setup_status(response: Response):
    response.headers['Cache-Control']='no-store'
    return {'available':setup_available()}

@router.post('/register',status_code=201)
def register(payload: SetupRequest,request: Request):
    check_login_limit(request,'workspace-setup')
    return register_first_workspace(payload)

@router.post('/reset-password')
def recover(payload: RecoveryRequest,request: Request,response: Response):
    check_login_limit(request,'password-recovery')
    result=reset_password(payload)
    cfg=security_config
    response.delete_cookie(cfg.COOKIE_NAME,path='/',httponly=True,secure=cfg.SECURE_COOKIE,samesite='strict')
    return result
