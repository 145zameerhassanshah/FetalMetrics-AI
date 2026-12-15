"""Create staff use case."""
import sqlite3
import uuid
import time
from fastapi import HTTPException
from backend.database.sqlite import database
from backend.utils.password import hash_password
from ..repository import audit, public_row

def create_staff(payload, user):
    password_hash=hash_password(payload.password)
    uid=str(uuid.uuid4());now=int(time.time())
    try:
        with database() as con:
            con.execute('BEGIN IMMEDIATE')
            con.execute('INSERT INTO users(id,organization_id,full_name,email,password_hash,role,active,created_at,updated_at) VALUES(?,?,?,?,?,?,1,?,?)',(uid,user.organization_id,payload.full_name,payload.email,password_hash,payload.role,now,now))
            audit(con,user,'staff.created',uid)
            return public_row(con,user.organization_id,uid)
    except sqlite3.IntegrityError:
        raise HTTPException(409,'Account could not be created. Check the email address.')
