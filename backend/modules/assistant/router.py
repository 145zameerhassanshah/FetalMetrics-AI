"""Local workspace assistant: deterministic, permission-aware answers, not a diagnostic LLM."""
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel
from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
from backend.modules.dashboard.repository import get_overview
router=APIRouter(prefix='/api/v1/assistant',tags=['Workspace assistant'],dependencies=[Depends(verify_request_origin)])
class Question(BaseModel):
    topic:Literal['workload','review','report','scale','measurement','comparison']
@router.post('/answer')
def answer(payload:Question,user=Depends(get_current_user)):
    if 'clinical.read' not in user.permissions:raise HTTPException(403,'Clinical workspace access is required.')
    topic=payload.topic
    if topic=='workload':
        d=get_overview(user.organization_id)
        return {'answer':f"Your organization has {d['total_patients']} registered patients, {d['today_scans']} examinations dated today, {d['pending_reviews']} images awaiting review, and {d['saved_reports']} examinations with saved reports.",'source':'Current workspace database','href':'/dashboard'}
    if topic=='review':
        d=get_overview(user.organization_id)
        return {'answer':f"There are {d['pending_reviews']} images awaiting a review decision. Open the review queue to inspect the original ultrasound and available measurements. A clinician must independently verify the decision.",'source':'Current workspace database and review workflow','href':'/dashboard/reviews'}
    answers={'report':('Open an examination, select View report, and review the images and measurements. An authorized clinician can save a reviewed version after all images have current accepted reviews. Use Print / Save PDF for the saved version.','/dashboard/reports'), 'scale':('A physical measurement requires a verified pixel-to-millimeter scale. The current automatic measurement engine recognizes calibrated HC18 reference images only. Other images may be stored and reviewed but an automatic millimeter value is unavailable.','/dashboard/about'), 'measurement':('HC stands for head circumference. The installed model estimates it from an anatomical contour and a verified scale. An AI result is not an independent clinician measurement or evidence of clinical validation.','/dashboard/about'), 'comparison':('Open a saved examination and choose Compare scans. Compare only measurements belonging to the same pregnancy and baby. Review their dates, source, scale, and method before interpreting differences.','/dashboard/ultrasounds')}
    text,href=answers[topic]
    return {'answer':text,'source':'Installed workspace help and measurement policy','href':href}
