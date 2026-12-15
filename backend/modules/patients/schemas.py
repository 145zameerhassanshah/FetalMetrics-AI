from datetime import date, timedelta
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator,
)


# =====================================================
# PATIENT INFORMATION
# =====================================================

class PatientInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    full_name: str = Field(
        min_length=2,
        max_length=150,
    )

    date_of_birth: date | None = None

    phone: str | None = Field(
        default=None,
        max_length=30,
    )

    email: str | None = Field(
        default=None,
        max_length=254,
    )

    address: str | None = Field(
        default=None,
        max_length=500,
    )

    notes: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator(
        "phone",
        "email",
        "address",
        "notes",
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if value is None:
            return None

        return value.strip() or None

    @field_validator("date_of_birth")
    @classmethod
    def validate_birth_date(cls, value):

        if value and value > date.today():

            raise ValueError(
                "Date of birth cannot be in the future."
            )

        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):

        if not value:
            return None

        parts = value.split("@")

        if (
            len(parts) != 2
            or not parts[0]
            or not parts[1]
            or "." not in parts[1]
            or parts[1].startswith(".")
            or parts[1].endswith(".")
            or any(c.isspace() for c in value)
        ):

            raise ValueError(
                "Enter a valid email address."
            )

        return value


class PatientCreate(PatientInput):

    confirm_duplicate: bool = False


# =====================================================
# PREGNANCY DATING METHODS
# =====================================================

DatingMethod = Literal[
    "unknown",
    "lmp",
    "ultrasound",
    "art",
    "clinician",
]


# =====================================================
# PREGNANCY INFORMATION
# =====================================================

class PregnancyUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    lmp_date: date | None = None

    estimated_due_date: date | None = None

    dating_method: DatingMethod = "unknown"

    dating_confirmed: bool = False

    notes: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value):

        if value is None:
            return None

        return value.strip() or None

    @field_validator("lmp_date")
    @classmethod
    def validate_lmp(cls, value):

        if value and value > date.today():

            raise ValueError(
                "Last period date cannot be in the future."
            )

        return value

    @model_validator(mode="after")
    def validate_dates(self):

        if (
            self.lmp_date
            and self.estimated_due_date
            and self.estimated_due_date
                <= self.lmp_date
        ):

            raise ValueError(
                "Delivery date must follow "
                "the last period date."
            )

        # LMP-based dates must be consistent.

        if (
            self.dating_method == "lmp"
            and self.lmp_date
            and self.estimated_due_date
        ):

            expected = (
                self.lmp_date
                + timedelta(days=280)
            )

            if self.estimated_due_date != expected:

                raise ValueError(
                    "Delivery date does not match "
                    "LMP-based dating."
                )

        return self


# =====================================================
# COMPLETE PREGNANCY VALIDATION
# =====================================================

class PregnancyInput(PregnancyUpdate):

    fetus_count: int | None = Field(
        default=None,
        ge=1,
        le=10,
        strict=True,
    )

    @model_validator(mode="after")
    def validate_registration(self):

        if (
            self.dating_method == "lmp"
            and not self.lmp_date
        ):

            raise ValueError(
                "Enter the last period date."
            )

        if (
            self.dating_method in (
                "ultrasound",
                "art",
                "clinician",
            )
            and not self.estimated_due_date
        ):

            raise ValueError(
                "Enter the documented delivery date."
            )

        if self.dating_confirmed:

            if self.dating_method == "unknown":

                raise ValueError(
                    "Select the dating method."
                )

            if not self.estimated_due_date:

                raise ValueError(
                    "Delivery date is required "
                    "for confirmation."
                )

        return self


class FetusCountConfirmation(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    fetus_count: int = Field(
        ge=1,
        le=10,
        strict=True,
    )
