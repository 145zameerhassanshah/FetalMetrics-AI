
from fastapi import APIRouter, HTTPException, Query

from .database import initialize_database
from .repository import (
    list_experiments,
    get_worst_cases,
    compare_experiments,
)

router = APIRouter(
    prefix="/api/v1/research",
    tags=["Research"]
)


@router.get("/experiments")
def experiments():
    initialize_database()

    return {
        "experiments": list_experiments(),
        "research_only": True,
        "note": (
            "Development experiment results. "
            "Not independent clinical validation."
        )
    }


@router.get("/experiments/{code}/worst-cases")
def worst_cases(
    code: str,
    limit: int = Query(default=10, ge=1, le=100)
):
    initialize_database()

    rows = get_worst_cases(code, limit)

    if rows is None:
        raise HTTPException(
            status_code=404,
            detail="Experiment not found"
        )

    return {
        "experiment": code,
        "cases": rows
    }


@router.get("/compare")
def compare(
    baseline: str,
    candidate: str
):
    initialize_database()

    if baseline == candidate:
        raise HTTPException(
            status_code=422,
            detail="Select two different experiments."
        )

    try:
        result = compare_experiments(
            baseline, candidate
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Experiments or paired cases not found."
        )

    return result
