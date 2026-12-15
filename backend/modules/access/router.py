import json,time,uuid
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from backend.database.sqlite import database
from backend.middleware.csrf import verify_request_origin
from backend.modules.staff.access import administrator
from .policy import CATALOG
router=APIRouter(prefix='/api/v1/access',tags=['Access management'],dependencies=[Depends(verify_request_origin)])
class RoleInput(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    permissions:list[str]=Field(max_length=20)
class Assignment(BaseModel):
    role_ids:list[str]=Field(max_length=50)
def audit(con,user,action,rid):
    con.execute('INSERT INTO audit_logs(id,organization_id,user_id,action,resource_type,resource_id,created_at) VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4()),user.organization_id,user.id,action,'access',rid,int(time.time())))
@router.get('')
def overview(user=Depends(administrator)):
    with database() as con:
        roles=[dict(r) for r in con.execute('SELECT id,name,permissions_json FROM access_roles WHERE organization_id=? ORDER BY name',(user.organization_id,))]
        staff=[dict(r) for r in con.execute("SELECT id,full_name,role FROM users WHERE organization_id=? AND role!='admin' ORDER BY full_name",(user.organization_id,))]
        for s in staff:
            s['custom']=bool(con.execute('SELECT 1 FROM access_policy WHERE user_id=?',(s['id'],)).fetchone())
            s['role_ids']=[r[0] for r in con.execute('SELECT a.role_id FROM access_assignments a JOIN access_roles r ON r.id=a.role_id WHERE a.user_id=? AND r.organization_id=?',(s['id'],user.organization_id))]
    for r in roles:r['permissions']=json.loads(r.pop('permissions_json'))
    return {'catalog':CATALOG,'roles':roles,'staff':staff}
def validate(payload):
    name=payload.name.strip(); grants=set(payload.permissions)
    if len(name)<2 or not grants.issubset(CATALOG):raise HTTPException(422,'Check role name and permissions.')
    if grants.intersection({'patients.write','scans.write','reviews.write','reports.write'}) and 'clinical.read' not in grants:raise HTTPException(422,'Clinical viewing access is required for clinical actions.')
    return name,json.dumps(sorted(grants))
@router.post('/roles',status_code=201)
def create(payload:RoleInput,user=Depends(administrator)):
    name,grants=validate(payload); rid=str(uuid.uuid4())
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        if con.execute('SELECT 1 FROM access_roles WHERE organization_id=? AND name=? COLLATE NOCASE',(user.organization_id,name)).fetchone():raise HTTPException(409,'Role name already exists.')
        con.execute('INSERT INTO access_roles VALUES(?,?,?,?)',(rid,user.organization_id,name,grants));audit(con,user,'access.role_created',rid)
    return {'id':rid}
@router.put('/roles/{rid}')
def update(rid:str,payload:RoleInput,user=Depends(administrator)):
    name,grants=validate(payload)
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        if con.execute('SELECT 1 FROM access_roles WHERE organization_id=? AND name=? COLLATE NOCASE AND id!=?',(user.organization_id,name,rid)).fetchone():raise HTTPException(409,'Role name already exists.')
        if not con.execute('UPDATE access_roles SET name=?,permissions_json=? WHERE id=? AND organization_id=?',(name,grants,rid,user.organization_id)).rowcount:raise HTTPException(404,'Role not found.')
        audit(con,user,'access.role_updated',rid)
    return {'status':'saved'}
@router.put('/users/{uid}')
def assign(uid:str,payload:Assignment,user=Depends(administrator)):
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        if not con.execute("SELECT 1 FROM users WHERE id=? AND organization_id=? AND role!='admin'",(uid,user.organization_id)).fetchone():raise HTTPException(404,'Staff account not found.')
        for rid in set(payload.role_ids):
            if not con.execute('SELECT 1 FROM access_roles WHERE id=? AND organization_id=?',(rid,user.organization_id)).fetchone():raise HTTPException(404,'Role not found.')
        con.execute('INSERT OR IGNORE INTO access_policy VALUES(?)',(uid,));con.execute('DELETE FROM access_assignments WHERE user_id=?',(uid,))
        con.executemany('INSERT INTO access_assignments VALUES(?,?)',[(uid,r) for r in set(payload.role_ids)])
        audit(con,user,'access.permissions_updated',uid)
    return {'status':'saved'}
