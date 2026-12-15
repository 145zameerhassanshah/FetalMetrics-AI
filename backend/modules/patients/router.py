"""Patient and pregnancy HTTP endpoints; use cases own transactions."""
from fastapi import APIRouter, Depends, Query
from backend.middleware.csrf import verify_request_origin
from backend.modules.patients.access import actor
from backend.modules.patients.schemas import FetusCountConfirmation
from backend.modules.patients.schemas import PatientCreate
from backend.modules.patients.schemas import PatientInput
from backend.modules.patients.schemas import PregnancyInput
from backend.modules.patients.schemas import PregnancyUpdate

from backend.modules.patients.crud.read import list_patients as list_patients_operation
from backend.modules.patients.crud.detail import detail as detail_operation
from backend.modules.patients.crud.create import create as create_operation
from backend.modules.patients.crud.update import update as update_operation
from backend.modules.patients.crud.archive import archive as archive_operation
from backend.modules.patients.crud.restore import restore as restore_operation
from backend.modules.pregnancies.crud.create import add_pregnancy as add_pregnancy_operation
from backend.modules.pregnancies.crud.read import get_pregnancy as get_pregnancy_operation
from backend.modules.pregnancies.crud.update import update_pregnancy as update_pregnancy_operation
from backend.modules.pregnancies.crud.confirm_fetuses import confirm_fetuses as confirm_fetuses_operation
from backend.modules.pregnancies.crud.close import close_pregnancy as close_pregnancy_operation

router = APIRouter(prefix="/api/v1/patients", tags=["Patients"], dependencies=[Depends(verify_request_origin)])

@router.get("")
def list_patients(
    q: str = Query("", max_length=150),
    archived: bool = False,
    offset: int = Query(0, ge=0),
    user=Depends(actor),
):

    return list_patients_operation(q, archived, offset, user)


@router.get("/{pid}")
def detail(
    pid: str,
    user=Depends(actor),
):

    return detail_operation(pid, user)


@router.post("", status_code=201)
def create(
    payload: PatientCreate,
    user=Depends(actor),
):

    return create_operation(payload, user)


@router.put("/{pid}")
def update(
    pid: str,
    payload: PatientInput,
    user=Depends(actor),
):

    return update_operation(pid, payload, user)


@router.patch("/{pid}/archive")
def archive(
    pid: str,
    user=Depends(actor),
):

    return archive_operation(pid, user)


@router.patch("/{pid}/restore")
def restore(
    pid: str,
    user=Depends(actor),
):

    return restore_operation(pid, user)


@router.post(
    "/{pid}/pregnancies",
    status_code=201,
)
def add_pregnancy(
    pid: str,
    payload: PregnancyInput,
    user=Depends(actor),
):

    return add_pregnancy_operation(pid, payload, user)


@router.get("/{pid}/pregnancies/{gid}")
def get_pregnancy(
    pid: str,
    gid: str,
    user=Depends(actor),
):

    return get_pregnancy_operation(pid, gid, user)


@router.put("/{pid}/pregnancies/{gid}")
def update_pregnancy(
    pid: str,
    gid: str,
    payload: PregnancyUpdate,
    user=Depends(actor),
):
    return update_pregnancy_operation(pid, gid, payload, user)


@router.patch(
    "/{pid}/pregnancies/{gid}/confirm-fetuses"
)
def confirm_fetuses(
    pid: str,
    gid: str,
    payload: FetusCountConfirmation,
    user=Depends(actor),
):

    return confirm_fetuses_operation(pid, gid, payload, user)


@router.patch(
    "/{pid}/pregnancies/{gid}/close"
)
def close_pregnancy(
    pid: str,
    gid: str,
    user=Depends(actor),
):

    return close_pregnancy_operation(pid, gid, user)
