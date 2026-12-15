"""Local first-workspace provisioning and operator-assisted recovery.
No open registration, email simulation, or account enumeration endpoint.
"""
import hashlib
import hmac
import os
import re
import secrets
import time
import uuid
from fastapi import HTTPException
from backend.database.sqlite import database
from backend.utils.password import hash_password
from .schemas import SetupRequest, RecoveryRequest

def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def is_empty(con) -> bool:
    return not (con.execute('SELECT 1 FROM users LIMIT 1').fetchone() or
                con.execute('SELECT 1 FROM organizations LIMIT 1').fetchone())

def setup_available() -> bool:
    key = os.getenv('FM_SETUP_KEY', '')
    with database() as con:
        return len(key) >= 32 and is_empty(con)

def audit(con, org_id, user_id, action):
    con.execute('INSERT INTO audit_logs (id,organization_id,user_id,action,resource_type,resource_id,created_at) VALUES (?,?,?,?,?,?,?)',
                (str(uuid.uuid4()),org_id,user_id,action,'user',user_id,int(time.time())))

def register_first_workspace(payload: SetupRequest):
    key = os.getenv('FM_SETUP_KEY', '')
    if len(key) < 32 or not hmac.compare_digest(digest(key),digest(payload.setup_key)):
        raise HTTPException(403,'Workspace setup is not authorized.')
    name, full_name, email = payload.organization_name.strip(),payload.full_name.strip(),payload.email.strip().lower()
    if not name or not full_name or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):
        raise HTTPException(400,'Enter valid workspace, name and email details.')
    hashed = hash_password(payload.password)
    now = int(time.time()); oid = str(uuid.uuid4()); uid = str(uuid.uuid4())
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        if not is_empty(con):
            raise HTTPException(409,'Workspace already exists. Ask your administrator for an account.')
        con.execute('INSERT INTO organizations(id,name,code,active,created_at,updated_at) VALUES (?,?,?,?,?,?)',(oid,name,'LOCAL',1,now,now))
        con.execute('INSERT INTO users(id,organization_id,full_name,email,password_hash,role,active,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)',(uid,oid,full_name,email,hashed,'admin',1,now,now))
        audit(con,oid,uid,'auth.workspace_created')
    return {'status':'created'}

def issue_recovery_code(email: str) -> str:
    """Only called by a trusted local system operator, never a public endpoint."""
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        user = con.execute('SELECT u.* FROM users u JOIN organizations o ON o.id=u.organization_id WHERE u.email=? AND u.active=1 AND o.active=1',(email.strip().lower(),)).fetchone()
        if not user:
            raise ValueError('No active account matches that email.')
        con.execute('DELETE FROM password_recovery_tokens WHERE expires_at<=? OR user_id=?',(now,user['id']))
        con.execute('INSERT INTO password_recovery_tokens(token_hash,user_id,password_fingerprint,expires_at) VALUES (?,?,?,?)',(digest(token),user['id'],digest(user['password_hash']),now+900))
        audit(con,user['organization_id'],user['id'],'auth.recovery_issued_by_local_operator')
    return token

def reset_password(payload: RecoveryRequest):
    token_hash = digest(payload.code.strip())
    hashed = hash_password(payload.password)
    now = int(time.time())
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row = con.execute('''SELECT t.*,u.password_hash,u.organization_id FROM password_recovery_tokens t JOIN users u ON u.id=t.user_id JOIN organizations o ON o.id=u.organization_id WHERE t.token_hash=? AND t.expires_at>? AND u.active=1 AND o.active=1''',(token_hash,now)).fetchone()
        if not row or not hmac.compare_digest(row['password_fingerprint'],digest(row['password_hash'])):
            raise HTTPException(400,'Recovery code is invalid or expired. Request a new code.')
        uid = row['user_id']
        con.execute('UPDATE users SET password_hash=?,updated_at=? WHERE id=?',(hashed,now,uid))
        con.execute('DELETE FROM password_recovery_tokens WHERE user_id=?',(uid,))
        con.execute('UPDATE user_sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL',(now,uid))
        audit(con,row['organization_id'],uid,'auth.password_recovered')
    return {'status':'password_updated'}
