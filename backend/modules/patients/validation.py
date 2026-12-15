"""Patient module: validation."""
from backend.modules.patients.pregnancy_service import resolve_dating
from backend.modules.patients.schemas import PregnancyInput
from datetime import date
from fastapi import HTTPException
from pydantic import ValidationError

def values(payload):

    data = payload.model_dump(mode="json")

    return tuple(
        data[key]
        for key in (
            "full_name",
            "date_of_birth",
            "phone",
            "email",
            "address",
            "notes",
        )
    )


def date_text(value):

    if value is None:
        return None

    if isinstance(value, date):
        return value.isoformat()

    return str(value)


def validate_resolved_dating(
    lmp,
    due,
    method,
    confirmed,
    notes=None,
):

    try:

        return PregnancyInput(
            lmp_date=lmp,
            estimated_due_date=due,
            dating_method=method,
            dating_confirmed=confirmed,
            notes=notes,
            fetus_count=None,
        )

    except ValidationError as exc:

        errors = exc.errors()

        message = (
            errors[0]["msg"]
            if errors
            else "Invalid pregnancy information."
        )

        raise HTTPException(
            status_code=422,
            detail=message,
        ) from exc


def resolve_dating_or_422(lmp_date=None, estimated_due_date=None, dating_method="unknown"):
    try:
        return resolve_dating(
            lmp_date=lmp_date,
            estimated_due_date=estimated_due_date,
            dating_method=dating_method,
        )
    except (ValueError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
