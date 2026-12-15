"""Account lifecycle tests against a migrated isolated database."""
import os
import time
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.sqlite import database
from backend.modules.accounts.service import issue_recovery_code, digest
assert Path(os.environ['FETALMETRICS_DB_PATH']).name=='test.db'
client=TestClient(app)
h={'Origin':'http://localhost:3000'}
key='test-only-setup-key-'+'x'*32
os.environ.pop('FM_SETUP_KEY',None)
assert client.get('/api/v1/auth/setup-status').json()=={'available':False}
base={'organization_name':'Test workspace','full_name':'Test administrator','email':'setup@example.invalid','password':'test-only-first-password','setup_key':key}
assert client.post('/api/v1/auth/register',headers=h,json=base).status_code==403
os.environ['FM_SETUP_KEY']=key
assert client.get('/api/v1/auth/setup-status').json()=={'available':True}
assert client.post('/api/v1/auth/register',json=base).status_code==403
assert client.post('/api/v1/auth/register',headers=h,json={**base,'setup_key':'wrong'}).status_code==403
r=client.post('/api/v1/auth/register',headers=h,json=base);assert r.status_code==201,r.text
assert client.get('/api/v1/auth/setup-status').json()=={'available':False}
assert client.post('/api/v1/auth/register',headers=h,json=base).status_code==409
r=client.post('/api/v1/auth/login',headers=h,json={'email':base['email'],'password':base['password']});assert r.status_code==200,r.text
assert r.json()['role']=='admin'
assert client.get('/api/v1/auth/me').status_code==200
other=TestClient(app);other.cookies.update(client.cookies)
code=issue_recovery_code(base['email'])
with database() as con:
    row=con.execute('SELECT token_hash FROM password_recovery_tokens').fetchone();assert row[0]==digest(code) and row[0]!=code
with database() as con:con.execute('UPDATE password_recovery_tokens SET expires_at=?',(int(time.time())-1,))
assert client.post('/api/v1/auth/reset-password',headers=h,json={'code':code,'password':'test-only-new-password'}).status_code==400
code=issue_recovery_code(base['email'])
assert client.post('/api/v1/auth/reset-password',json={'code':code,'password':'test-only-new-password'}).status_code==403
r=client.post('/api/v1/auth/reset-password',headers=h,json={'code':code,'password':'test-only-new-password'});assert r.status_code==200,r.text
assert other.get('/api/v1/auth/me').status_code==401
assert client.post('/api/v1/auth/reset-password',headers=h,json={'code':code,'password':'test-only-another-password'}).status_code==400
assert client.post('/api/v1/auth/login',headers=h,json={'email':base['email'],'password':base['password']}).status_code==401
assert client.post('/api/v1/auth/login',headers=h,json={'email':base['email'],'password':'test-only-new-password'}).status_code==200
assert client.post('/api/v1/auth/logout',headers=h).status_code==200
assert client.get('/api/v1/auth/me').status_code==401
print('Account setup, reset, expiry, replay, session revocation and logout passed.')
