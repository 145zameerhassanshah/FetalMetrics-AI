"""Change status use case."""
import time
from fastapi import HTTPException
from backend.database.sqlite import database
from ..repository import audit, public_row

def change_status(user_id, payload, user):
    target=str(user_id)
    with database() as con:
        con.execute('BEGIN IMMEDIATE')
        row=public_row(con,user.organization_id,target)
        if row['role']=='admin':raise HTTPException(403,'Administrator accounts cannot be changed here.')
        now=int(time.time())
        con.execute('UPDATE users SET active=?,updated_at=? WHERE id=? AND organization_id=?',(int(payload.active),now,target,user.organization_id))
        if not payload.active:con.execute('UPDATE user_sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL',(now,target))
        audit(con,user,'staff.activated' if payload.active else 'staff.deactivated',target)
        return public_row(con,user.organization_id,target)
