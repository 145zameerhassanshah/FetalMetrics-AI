"""Persistent personal activity inbox; no patient identifiers in messages."""
from fastapi import APIRouter, Depends, Query, HTTPException
from backend.database.sqlite import database
from backend.middleware.authentication import get_current_user
from backend.middleware.csrf import verify_request_origin
router=APIRouter(prefix='/api/v1/notifications',tags=['Notifications'],dependencies=[Depends(verify_request_origin)])
MESSAGES={'examination.create':'Examination created','examination.update':'Examination updated','examination.review_recorded':'Measurement review saved','examination.report_finalized':'Report finalized','access.permissions_updated':'Workspace access updated','examination.analysis_completed':'Analysis finished','examination.analysis_failed':'Analysis could not be completed','examination.analysis_finished':'Analysis finished','examination.analysis_scale_unavailable':'Measurement scale unavailable'}
# Only the actor's own events, plus access changes directed to the account.
WHERE="a.organization_id=? AND (a.user_id=? OR (a.action='access.permissions_updated' AND a.resource_id=?)) AND a.action IN ("+','.join('?' for _ in MESSAGES)+")"
def args(user):return (user.organization_id,user.id,user.id,*MESSAGES)
@router.get('')
def inbox(limit:int=Query(30,ge=1,le=100),user=Depends(get_current_user)):
    with database() as con:
        rows=con.execute('SELECT a.id,a.action,a.created_at, EXISTS(SELECT 1 FROM activity_receipts r WHERE r.user_id=? AND r.event_id=a.id) AS read FROM audit_logs a WHERE '+WHERE+' ORDER BY a.created_at DESC,a.id DESC LIMIT ?', (user.id,*args(user),limit)).fetchall()
        unread=con.execute('SELECT COUNT(*) FROM audit_logs a WHERE '+WHERE+' AND NOT EXISTS(SELECT 1 FROM activity_receipts r WHERE r.user_id=? AND r.event_id=a.id)',(*args(user),user.id)).fetchone()[0]
    return {'unread':unread,'items':[{'id':r['id'],'title':MESSAGES[r['action']],'created_at':r['created_at'],'read':bool(r['read'])} for r in rows]}
@router.post('/read-all')
def read_all(user=Depends(get_current_user)):
    with database() as con:con.execute('INSERT OR IGNORE INTO activity_receipts SELECT ?,a.id FROM audit_logs a WHERE '+WHERE,(user.id,*args(user)))
    return {'status':'saved'}
@router.post('/{event_id}/read')
def read(event_id:str,user=Depends(get_current_user)):
    with database() as con:
        if not con.execute('SELECT 1 FROM audit_logs a WHERE '+WHERE+' AND a.id=?',(*args(user),event_id)).fetchone():raise HTTPException(404,'Notification not found.')
        con.execute('INSERT OR IGNORE INTO activity_receipts VALUES(?,?)',(user.id,event_id))
    return {'status':'saved'}
