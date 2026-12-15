"""Organization-scoped work queue and immutable experimental report snapshots."""
import json
import time
import uuid
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database.sqlite import database
from backend.middleware.csrf import verify_request_origin
from .review_router import actor
from .examination_repository import examination_or_404, serialize_examination, audit, measurement_metadata

router=APIRouter(prefix='/api/v1/workflow',tags=['Scan Workflow'],dependencies=[Depends(verify_request_origin)])

@router.get('/queue')
def queue(offset:int=Query(0,ge=0),limit:int=Query(20,ge=1,le=100),user=Depends(actor)):
    query='''FROM examination_images i JOIN examination_links e ON e.study_id=i.study_id
    JOIN studies s ON s.id=e.study_id JOIN fetuses f ON f.id=e.fetus_id
    JOIN pregnancies g ON g.id=f.pregnancy_id JOIN patients p ON p.id=g.patient_id
    WHERE p.organization_id=? AND p.status='active' AND g.status='active' AND s.status='active'
    AND i.analysis_status NOT IN ('pending','processing')
    AND NOT EXISTS(SELECT 1 FROM examination_reviews r WHERE r.image_id=i.id AND r.image_revision=i.updated_at)'''
    with database() as con:
        total=con.execute('SELECT COUNT(*) '+query,(user.organization_id,)).fetchone()[0]
        rows=con.execute('SELECT s.id AS scan_id,s.study_code,p.patient_code,p.full_name,f.label AS baby,e.examination_date,i.id AS image_id,i.original_filename,i.analysis_status '+query+' ORDER BY e.examination_date DESC,i.id LIMIT ? OFFSET ?',(user.organization_id,limit,offset)).fetchall()
        return {'items':[dict(r) for r in rows],'total':total}

def report_rows(con, scan_id):
    rows=con.execute('SELECT * FROM examination_reports WHERE study_id=? ORDER BY version DESC',(scan_id,)).fetchall()
    return [{'id':r['id'],'version':r['version'],'created_at':r['created_at'],'snapshot':json.loads(r['snapshot_json'])} for r in rows]

@router.get('/reports/{scan_id}')
def reports(scan_id:UUID,user=Depends(actor)):
    with database() as con:
        examination_or_404(con,user,str(scan_id))
        return {'reports':report_rows(con,str(scan_id))}

@router.post('/reports/{scan_id}',status_code=201)
def finalize(scan_id:UUID,user=Depends(actor)):
    if user.role!='clinician' or 'reports.write' not in user.permissions: raise HTTPException(403,'Only authorized clinicians can finalize a report.')
    sid=str(scan_id)
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        record=examination_or_404(con,user,sid,require_active=True)
        images=con.execute('SELECT * FROM examination_images WHERE study_id=? ORDER BY id',(sid,)).fetchall()
        if not images: raise HTTPException(409,'Add an ultrasound before finalizing.')
        results=[]
        for i in images:
            if i['analysis_status'] in ('pending','processing'): raise HTTPException(409,'Analysis is not finished.')
            r=con.execute('SELECT * FROM examination_reviews WHERE image_id=? AND image_revision=? ORDER BY rowid DESC LIMIT 1',(i['id'],i['updated_at'])).fetchone()
            if r is None or r['review_status']=='rejected': raise HTTPException(409,'Every image must have a current accepted review. Rejected scans cannot be finalized.')
            results.append({'image_id':i['id'],'filename':i['original_filename'],'ai_hc_mm':i['hc_mm'],'calibration_source':i['calibration_source'],'pixel_size_mm':i['pixel_size_mm'],'review':dict(r),'model_code':i['model_code'],**measurement_metadata(i)})
        summary=serialize_examination(record)
        snapshot={'scan':summary,'measurements':results,'finalized_by':user.full_name,'clinical_use':False}
        encoded=json.dumps(snapshot,sort_keys=True,allow_nan=False,default=str)
        latest=con.execute('SELECT version,snapshot_json FROM examination_reports WHERE study_id=? ORDER BY version DESC LIMIT 1',(sid,)).fetchone()
        if latest and latest['snapshot_json']==encoded: raise HTTPException(409,'This report version already exists.')
        version=latest['version']+1 if latest else 1
        con.execute('INSERT INTO examination_reports VALUES (?,?,?,?,?,?)',(str(uuid.uuid4()),sid,version,user.id,int(time.time()),encoded))
        audit(con,user,'examination.report_finalized',sid)
        return {'reports':report_rows(con,sid)}
