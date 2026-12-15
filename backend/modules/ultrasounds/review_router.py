"""Independent review of experimental ultrasound measurements."""
import time
import uuid
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from backend.database.sqlite import database
from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
from .examination_repository import image_or_404, require_access, audit

router=APIRouter(prefix='/api/v1/reviews',tags=['Measurement Reviews'],dependencies=[Depends(verify_request_origin)])

class ReviewInput(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False,str_strip_whitespace=True)
    review_status: Literal['confirmed','corrected','rejected']
    clinician_hc_mm: float | None=Field(default=None,gt=0)
    notes: str=Field(min_length=3,max_length=2000)
    independently_verified: Literal[True]
    image_revision: int

def actor(user=Depends(get_current_user)):
    require_access(user)
    return user

def response(con,image):
    rows=[dict(r) for r in con.execute('SELECT * FROM examination_reviews WHERE image_id=? ORDER BY rowid DESC',(image['id'],))]
    return {'latest':next((r for r in rows if r['image_revision']==image['updated_at']),None),'reviews':rows}

@router.get('/{examination_id}/{image_id}')
def get_reviews(examination_id: UUID,image_id: UUID,user=Depends(actor)):
    with database() as con:
        image=image_or_404(con,user,str(examination_id),str(image_id))
        return response(con,image)

@router.post('/{examination_id}/{image_id}',status_code=201)
def save_review(examination_id: UUID,image_id: UUID,payload: ReviewInput,user=Depends(actor)):
    if user.role!='clinician': raise HTTPException(403,'Only clinicians can record measurement reviews.')
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        image=image_or_404(con,user,str(examination_id),str(image_id),require_active=True)
        if image['analysis_status'] in ('pending','processing') or image['updated_at']!=payload.image_revision:
            raise HTTPException(409,'Scan changed. Refresh before recording a review.')
        ai=image['hc_mm'] if image['analysis_status']=='completed' else None
        value=payload.clinician_hc_mm
        if payload.review_status=='confirmed':
            if ai is None or value is not None: raise HTTPException(422,'A completed AI measurement is required for confirmation.')
            value=ai
        elif payload.review_status=='corrected':
            if value is None: raise HTTPException(422,'Enter an independently measured HC.')
        elif value is not None: raise HTTPException(422,'Rejected measurements cannot have a value.')
        con.execute('''INSERT INTO examination_reviews(id,image_id,reviewed_by,reviewer_name,review_status,ai_hc_mm,clinician_hc_mm,notes,created_at,image_revision) VALUES (?,?,?,?,?,?,?,?,?,?)''',
            (str(uuid.uuid4()),str(image_id),user.id,user.full_name,payload.review_status,ai,value,payload.notes,int(time.time()),payload.image_revision))
        audit(con,user,'examination.review_recorded',str(examination_id))
        return response(con,image)
