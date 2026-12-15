from typing import Awaitable, Callable
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Query,
    UploadFile,
)
from fastapi.responses import FileResponse, Response

from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
from backend.schemas.auth_schema import UserResponse
from backend.ai.ruler_calibration import RulerCalibration

from .examination_schemas import (
    ExaminationCreate,
    ExaminationUpdate,
    ExaminationDetail,
    ExaminationListResponse,
    ExaminationUploadResponse,
    ExaminationAnalysisResponse,
    ExaminationStatusResponse,
    MeasurementComparisonResponse,
)

from .examination_repository import (
    require_access,
    create_examination,
    list_examinations,
    get_examination,
    update_examination,
    change_examination_status,
    measurement_history,
)

from .examination_storage import (
    upload_examination_image,
    get_image_file,
)

from .examination_service import (
    analyze_examination_image,
    upload_and_analyze,
)


# Authentication and authorization

def examination_user(
    user: UserResponse = Depends(get_current_user),
) -> UserResponse:
    require_access(user)
    return user


PRIVATE_HEADERS = {
    "Cache-Control": "private, no-store, max-age=0",
    "Pragma": "no-cache",
    "X-Content-Type-Options": "nosniff",
}


# Examination router

def create_examination_router(
    inference: Callable[..., Awaitable[dict]],
):
    router = APIRouter(
        prefix="/api/v1/examinations",
        tags=["Ultrasound Examinations"],
        dependencies=[Depends(verify_request_origin)],
    )

    # 1. List examinations

    @router.get(
        "",
        response_model=ExaminationListResponse,
    )
    def list_records(
        q: str = Query(default="", max_length=150),
        patient_id: UUID | None = None,
        pregnancy_id: UUID | None = None,
        fetus_id: UUID | None = None,
        archived: bool = False,
        offset: int = Query(default=0, ge=0),
        page_size: int = Query(default=50, ge=1, le=100),
        user: UserResponse = Depends(examination_user),
    ):
        return list_examinations(
            user=user,
            q=q,
            patient_id=patient_id,
            pregnancy_id=pregnancy_id,
            fetus_id=fetus_id,
            archived=archived,
            offset=offset,
            page_size=page_size,
        )

    # 2. Register examination

    @router.post(
        "",
        response_model=ExaminationDetail,
        status_code=201,
    )
    def register_examination(
        payload: ExaminationCreate,
        user: UserResponse = Depends(examination_user),
    ):
        return create_examination(user, payload)

    # 3. Measurement comparison

    @router.get(
        "/measurements/compare",
        response_model=MeasurementComparisonResponse,
    )
    def compare_measurements(
        patient_id: UUID,
        pregnancy_id: UUID,
        fetus_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        return measurement_history(
            user,
            patient_id,
            pregnancy_id,
            fetus_id,
        )

    # 4. Examination details

    @router.get(
        "/{examination_id}",
        response_model=ExaminationDetail,
    )
    def examination_details(
        examination_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        return get_examination(
            user,
            str(examination_id),
        )

    # 5. Update examination

    @router.put(
        "/{examination_id}",
        response_model=ExaminationDetail,
    )
    def edit_examination(
        examination_id: UUID,
        payload: ExaminationUpdate,
        user: UserResponse = Depends(examination_user),
    ):
        return update_examination(
            user,
            str(examination_id),
            payload,
        )

    # 6. Archive examination

    @router.patch(
        "/{examination_id}/archive",
        response_model=ExaminationStatusResponse,
    )
    def archive_examination(
        examination_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        return change_examination_status(
            user,
            str(examination_id),
            "archived",
        )

    # 7. Restore examination

    @router.patch(
        "/{examination_id}/restore",
        response_model=ExaminationStatusResponse,
    )
    def restore_examination(
        examination_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        return change_examination_status(
            user,
            str(examination_id),
            "active",
        )

    # 8. Upload ultrasound image

    @router.post(
        "/{examination_id}/images",
        response_model=ExaminationUploadResponse,
        status_code=201,
    )
    async def upload_image(
        examination_id: UUID,
        file: UploadFile = File(...),
        user: UserResponse = Depends(examination_user),
    ):
        try:
            return await upload_examination_image(
                user,
                str(examination_id),
                file,
            )
        finally:
            await file.close()

    # 9. Upload and automatic AI analysis

    @router.post(
        "/{examination_id}/automatic",
        response_model=ExaminationAnalysisResponse,
        status_code=201,
    )
    async def automatic_analysis(
        examination_id: UUID,
        file: UploadFile = File(...),
        user: UserResponse = Depends(examination_user),
    ):
        try:
            return await upload_and_analyze(
                user,
                str(examination_id),
                file,
                inference,
            )
        finally:
            await file.close()

    # 10. Analyze existing image or retry

    @router.post(
        "/{examination_id}/images/{image_id}/analyze",
        response_model=ExaminationAnalysisResponse,
    )
    async def analyze_image(
        examination_id: UUID,
        image_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        return await analyze_examination_image(
            user,
            str(examination_id),
            str(image_id),
            inference,
        )

    @router.post(
        "/{examination_id}/images/{image_id}/ruler-analysis",
        response_model=ExaminationAnalysisResponse,
    )
    async def analyze_with_ruler(
        examination_id: UUID,
        image_id: UUID,
        payload: RulerCalibration,
        user: UserResponse = Depends(examination_user),
    ):
        return await analyze_examination_image(
            user, str(examination_id), str(image_id), inference, ruler=payload,
        )

    # 11. View original ultrasound

    @router.get(
        "/{examination_id}/images/{image_id}/original"
    )
    def view_original(
        examination_id: UUID,
        image_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        result = get_image_file(
            user,
            str(examination_id),
            str(image_id),
            overlay=False,
        )

        if "content" in result:
            return Response(content=result["content"], media_type="image/png", headers=PRIVATE_HEADERS)
        return FileResponse(
            path=result["path"],
            media_type=result["mime_type"],
            headers=PRIVATE_HEADERS,
        )

    # 12. View AI segmentation overlay

    @router.get(
        "/{examination_id}/images/{image_id}/overlay"
    )
    def view_overlay(
        examination_id: UUID,
        image_id: UUID,
        user: UserResponse = Depends(examination_user),
    ):
        result = get_image_file(
            user,
            str(examination_id),
            str(image_id),
            overlay=True,
        )

        return FileResponse(
            path=result["path"],
            media_type="image/png",
            headers=PRIVATE_HEADERS,
        )

    return router
