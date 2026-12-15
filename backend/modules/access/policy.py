"""Custom grants restrict, never expand, existing professional access boundaries."""
import json
from fastapi import HTTPException
from backend.database.sqlite import database

CLINICAL={'clinical.read','patients.write','scans.write','reviews.write','reports.write'}
CATALOG=sorted(CLINICAL|{'research.access'})

def ceiling(role):
    if role=='admin':return {'clinical.read','patients.write','scans.write','research.access','administration'}
    if role=='clinician':return CLINICAL
    if role=='researcher':return {'research.access'}
    return set()

def effective(user):
    maximum=ceiling(user.role)
    if user.role=='admin':return maximum
    with database() as con:
        restricted=con.execute('SELECT 1 FROM access_policy WHERE user_id=?',(user.id,)).fetchone()
        if not restricted:return maximum
        rows=con.execute('SELECT r.permissions_json FROM access_roles r JOIN access_assignments a ON a.role_id=r.id WHERE a.user_id=? AND r.organization_id=?',(user.id,user.organization_id)).fetchall()
    grants=set()
    for row in rows:grants.update(json.loads(row[0]))
    grants &= maximum
    if 'clinical.read' not in grants:grants-=CLINICAL
    return grants

def enforce(request, user):
    path=request.url.path.rstrip('/')
    method=request.method
    if path.startswith('/api/v1/patients'):
        required='clinical.read' if method=='GET' else 'patients.write'
    elif path.startswith('/api/v1/examinations'):
        required='clinical.read' if method=='GET' else 'scans.write'
    elif path.startswith('/api/v1/reviews'):
        required='clinical.read' if method=='GET' else 'reviews.write'
    elif path.startswith('/api/v1/workflow'):
        required='clinical.read' if method=='GET' else 'reports.write'
    elif path.startswith('/api/v1/dashboard'):
        required='clinical.read'
    elif path.startswith(('/api/v1/research','/api/v1/studies')) or path=='/analyze':
        required='research.access'
    else:return
    if required not in user.permissions:raise HTTPException(403,'You do not have access to this action.')
