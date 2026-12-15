"""Scoped staff persistence helpers."""
import time
import uuid
from fastapi import HTTPException

def audit(con,user,action,target):
    con.execute('INSERT INTO audit_logs(id,organization_id,user_id,action,resource_type,resource_id,created_at) VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4()),user.organization_id,user.id,action,'user',target,int(time.time())))

def public_row(con,org,id):
    row=con.execute('SELECT id,full_name,email,role,active,created_at FROM users WHERE organization_id=? AND id=?',(org,id)).fetchone()
    if not row:raise HTTPException(404,'Account not found.')
    return {**dict(row),'active':bool(row['active'])}
