"""Staff HTTP endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from backend.middleware.csrf import verify_request_origin
from .access import administrator
from .schemas import StaffCreate, StaffStatus
from .crud.read import list_staff as list_staff_operation
from .crud.create import create_staff as create_staff_operation
from .crud.status import change_status as change_status_operation
from .crud.audit import list_audit as list_audit_operation

router = APIRouter(prefix="/api/v1/staff", tags=["Staff"], dependencies=[Depends(verify_request_origin)])

@router.get('')
def list_staff(user=Depends(administrator)):
    return list_staff_operation(user)


@router.post('',status_code=201)
def create_staff(payload:StaffCreate,user=Depends(administrator)):
    return create_staff_operation(payload, user)


@router.patch('/{user_id}/status')
def change_status(user_id:UUID,payload:StaffStatus,user=Depends(administrator)):
    return change_status_operation(user_id, payload, user)


@router.get('/audit')
def list_audit(offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), user=Depends(administrator)):
    return list_audit_operation(offset, limit, user)
