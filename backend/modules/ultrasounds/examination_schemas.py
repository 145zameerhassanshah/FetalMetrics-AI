from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


# =====================================================
# EXAMINATION STATUS
# =====================================================

ExaminationStatus = Literal[
    "active",
    "archived",
]


AnalysisStatus = Literal[
    "pending",
    "processing",
    "completed",
    "scale_unavailable",
    "failed",
]


# =====================================================
# BASE SCHEMA
# =====================================================

class ExaminationSchema(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )


# =====================================================
# CREATE EXAMINATION
# =====================================================

class ExaminationCreate(ExaminationSchema):

    patient_id: UUID

    pregnancy_id: UUID

    fetus_id: UUID

    examination_date: date = Field(
        default_factory=date.today
    )

    laboratory_name: str | None = Field(
        default=None,
        max_length=150,
    )

    @field_validator("examination_date")
    @classmethod
    def validate_examination_date(cls, value):

        if value > date.today():

            raise ValueError(
                "Examination date cannot be in the future."
            )

        return value

    @field_validator("laboratory_name")
    @classmethod
    def normalize_laboratory(cls, value):

        if value is None:
            return None

        return value.strip() or None


# =====================================================
# UPDATE EXAMINATION
# =====================================================

class ExaminationUpdate(ExaminationSchema):

    examination_date: date | None = None

    laboratory_name: str | None = Field(
        default=None,
        max_length=150,
    )

    @field_validator("examination_date")
    @classmethod
    def validate_examination_date(cls, value):

        if value and value > date.today():

            raise ValueError(
                "Examination date cannot be in the future."
            )

        return value

    @field_validator("laboratory_name")
    @classmethod
    def normalize_laboratory(cls, value):

        if value is None:
            return None

        return value.strip() or None


# =====================================================
# PATIENT SUMMARY
# =====================================================

class ExaminationPatient(ExaminationSchema):

    id: str

    patient_code: str

    full_name: str

    date_of_birth: date | None = None

    status: str


# =====================================================
# PREGNANCY SUMMARY
# =====================================================

class ExaminationPregnancy(ExaminationSchema):

    id: str

    pregnancy_number: int = Field(
        ge=1
    )

    status: str

    lmp_date: date | None = None

    estimated_due_date: date | None = None

    dating_method: str = "unknown"

    dating_confirmed: bool = False


# =====================================================
# BABY SUMMARY
# =====================================================

class ExaminationFetus(ExaminationSchema):

    id: str

    fetus_number: int = Field(
        ge=1
    )

    label: str


# =====================================================
# GESTATIONAL AGE AT EXAMINATION
# =====================================================

class ExaminationGestationalAge(ExaminationSchema):

    weeks: int = Field(
        ge=0
    )

    days: int = Field(
        ge=0,
        le=6,
    )

    total_days: int = Field(
        ge=0
    )

    as_of: date

    display: str

    dating_confirmed: bool = False


# =====================================================
# IMAGE RECORD
# =====================================================

class ReflectionCheck(BaseModel):
    status: Literal["measured", "repeat_failed", "unavailable"]
    difference_mm: float | None = Field(default=None, ge=0)


class DualCheck(BaseModel):
    policy: str
    status: Literal["withheld", "checks_passed"]
    difference_mm: float | None = None
    mask_overlap: float | None = None
    reasons: list[str]
    primary_checkpoint: str | None = None
    secondary_checkpoint: str | None = None


class TechnicalQuality(BaseModel):
    dual_check: DualCheck | None = None
    status: Literal["check_required", "no_flags"]
    flags: list[str]
    reflection_check: ReflectionCheck | None = None


class ReferenceErrorBand(BaseModel):
    absolute_error_bound_mm: float = Field(ge=0)
    successful_groups: int
    failed_cases: int
    calibration_cases: int
    nominal_coverage: float
    scope: str


class ExaminationImage(ExaminationSchema):

    technical_quality: TechnicalQuality | None = None
    reference_error_band: ReferenceErrorBand | None = None

    id: str

    study_id: str

    original_filename: str

    mime_type: Literal[
        "image/png",
        "image/jpeg",
        "application/dicom",
    ]

    file_size: int = Field(
        gt=0,
        le=10485760,
    )

    image_width: int = Field(
        gt=0
    )

    image_height: int = Field(
        gt=0
    )

    analysis_status: AnalysisStatus

    calibration_source: str | None = None

    pixel_size_mm: float | None = Field(
        default=None,
        gt=0,
    )

    hc_mm: float | None = Field(
        default=None,
        gt=0,
    )

    model_code: str | None = None

    analysis_message: str | None = None

    original_url: str

    overlay_url: str | None = None

    created_at: int

    updated_at: int


# =====================================================
# EXAMINATION SUMMARY
# =====================================================

class ExaminationSummary(ExaminationSchema):

    id: str

    study_code: str

    status: ExaminationStatus

    examination_date: date

    laboratory_name: str | None = None

    patient: ExaminationPatient

    pregnancy: ExaminationPregnancy

    fetus: ExaminationFetus

    gestational_age: (
        ExaminationGestationalAge | None
    ) = None

    image_count: int = Field(
        default=0,
        ge=0,
    )

    completed_count: int = Field(
        default=0,
        ge=0,
    )

    created_at: str

    updated_at: str


# =====================================================
# COMPLETE EXAMINATION DETAILS
# =====================================================

class ExaminationDetail(
    ExaminationSummary
):

    images: list[ExaminationImage] = Field(
        default_factory=list
    )


# =====================================================
# EXAMINATION LIST RESPONSE
# =====================================================

class ExaminationListResponse(
    ExaminationSchema
):

    examinations: list[
        ExaminationSummary
    ] = Field(
        default_factory=list
    )

    total: int = Field(
        ge=0
    )

    page_size: int = Field(
        gt=0
    )

    offset: int = Field(
        ge=0
    )


# =====================================================
# UPLOAD RESPONSE
# =====================================================

class ExaminationUploadResponse(
    ExaminationSchema
):

    examination_id: str

    image: ExaminationImage

    message: str


# =====================================================
# ANALYSIS RESPONSE
# =====================================================

class ExaminationAnalysisResponse(
    ExaminationSchema
):

    examination_id: str

    image: ExaminationImage

    message: str


# =====================================================
# ARCHIVE AND RESTORE RESPONSE
# =====================================================

class ExaminationStatusResponse(
    ExaminationSchema
):

    id: str

    status: ExaminationStatus


# =====================================================
# MEASUREMENT HISTORY
# =====================================================

class MeasurementHistoryPoint(
    ExaminationSchema
):

    examination_id: str

    study_code: str

    image_id: str

    examination_date: date

    laboratory_name: str | None = None

    gestational_age: (
        ExaminationGestationalAge | None
    ) = None

    hc_mm: float = Field(
        gt=0
    )

    calibration_source: str

    model_code: str | None = None


# =====================================================
# MEASUREMENT COMPARISON
# =====================================================

class MeasurementComparisonResponse(
    ExaminationSchema
):

    patient_id: str

    pregnancy_id: str

    fetus_id: str

    fetus_label: str

    measurement: Literal["HC"] = "HC"

    unit: Literal["mm"] = "mm"

    measurements: list[
        MeasurementHistoryPoint
    ] = Field(
        default_factory=list
    )

    total_measurements: int = Field(
        default=0,
        ge=0,
    )

    latest_hc_mm: float | None = Field(
        default=None,
        gt=0,
    )

    previous_hc_mm: float | None = Field(
        default=None,
        gt=0,
    )

    difference_mm: float | None = None
