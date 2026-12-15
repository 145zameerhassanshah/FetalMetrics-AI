"""Operator-verified image ruler calibration, with original-coordinate provenance."""
import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from fastapi import HTTPException


class RulerPoint(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class RulerCalibration(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    start: RulerPoint
    end: RulerPoint
    distance_mm: float = Field(gt=0)
    original_ruler_confirmed: Literal[True]
    equal_axes_confirmed: Literal[True]
    image_revision: int


def resolve_ruler(payload, image, user):
    if user.role != 'clinician' or 'reviews.write' not in user.permissions:
        raise HTTPException(403, 'An authorized clinician must confirm the image ruler.')
    if image['analysis_status'] not in ('scale_unavailable', 'failed') or image['updated_at'] != payload.image_revision:
        raise HTTPException(409, 'Image status has changed. Refresh before setting the ruler.')
    w, h = image['image_width'], image['image_height']
    for point in (payload.start, payload.end):
        if not (0 <= point.x < w and 0 <= point.y < h):
            raise HTTPException(422, 'Select two points inside the original ultrasound.')
    pixels = math.hypot(payload.end.x-payload.start.x, payload.end.y-payload.start.y)
    if pixels < 10:
        raise HTTPException(422, 'Use a longer device ruler interval of at least ten image pixels.')
    scale = payload.distance_mm/pixels
    if not math.isfinite(scale) or scale <= 0:
        raise HTTPException(422, 'Invalid ruler distance.')
    return {'pixel_size_mm': scale, 'source': 'CLINICIAN_RULER',
            'details': {**payload.model_dump(), 'operator_id': str(user.id),
                        'image_sha256': image['sha256'], 'distance_pixels': pixels,
                        'pixel_size_mm': scale}}
