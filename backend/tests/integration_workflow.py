"""Exercise the real API against isolated synthetic test records; no trained weights needed."""
import io
import os
from datetime import date
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
from backend.database.session import SessionLocal
from backend.models import Organization, User
from backend.utils.password import hash_password
from backend.modules.ultrasounds import examination_storage
from backend.main import app

# This helper must not be executed against the application database.
path=Path(os.environ['FETALMETRICS_DB_PATH']).resolve()
assert path.name=='test.db' and 'tmp' in str(path).lower(), 'Isolated temporary database required'
examination_storage.STORAGE_ROOT=path.parent/'images'
with SessionLocal() as db:
    org=Organization(name='Synthetic QA',code='QA'); other=Organization(name='Other QA',code='QA2')
    db.add_all([org,other]); db.flush()
    for name,role,org_id in [('admin','admin',org.id),('clinician','clinician',org.id),('other','clinician',other.id),('researcher','researcher',org.id)]:
        db.add(User(organization_id=org_id,full_name=name,email=f'{name}@example.invalid',password_hash=hash_password('test-only-password-123'),role=role))
    db.commit()
# TestClient without lifespan: actual calibration rejects unknown PNG before model inference.
client=TestClient(app)
h={'Origin':'http://localhost:3000'}
def login(name):
    r=client.post('/api/v1/auth/login',headers=h,json={'email':f'{name}@example.invalid','password':'test-only-password-123'}); assert r.status_code==200,r.text

def get_json(url, *required_keys):
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code, response.text)
    body = response.json()
    assert isinstance(body, dict) and all(k in body for k in required_keys), (url, required_keys, body)
    return body

def post(url,payload,expected=201):
    r=client.post(url,headers=h,json=payload);assert r.status_code==expected,(url,r.status_code,r.text);return r.json()

assert client.get('/api/v1/examinations').status_code==401
assert client.get('/api/v1/workflow/queue').status_code==401, 'Review Queue route missing or not protected; verify installed workflow router.'
assert client.post('/api/v1/auth/login',json={'email':'admin@example.invalid','password':'test-only-password-123'}).status_code==403
login('clinician')
# Exercise each newly separated CRUD operation, including negative cases.
crud_patient=post('/api/v1/patients',{'full_name':'CRUD Test Patient'})
cp='/api/v1/patients/'+crud_patient['id']
assert client.get(cp).json()['patient']['id']==crud_patient['id']
assert any(r['id']==crud_patient['id'] for r in client.get('/api/v1/patients',params={'q':'CRUD Test'}).json()['patients'])
r=client.put(cp,headers=h,json={'full_name':'CRUD Updated Patient'});assert r.status_code==200,r.text
assert r.json()['full_name']=='CRUD Updated Patient'
assert client.patch(cp+'/archive',headers=h).status_code==200
assert client.put(cp,headers=h,json={'full_name':'Blocked Change'}).status_code==409
assert client.patch(cp+'/restore',headers=h).status_code==200
cg=post(cp+'/pregnancies',{})
pg=cp+'/pregnancies/'+cg['id']
assert client.get(pg).status_code==200
r=client.put(pg,headers=h,json={'notes':'QA update'});assert r.status_code==200,r.text
assert r.json()['notes']=='QA update'
r=client.patch(pg+'/confirm-fetuses',headers=h,json={'fetus_count':1});assert r.status_code==200,r.text
assert len(r.json()['fetuses'])==1
assert client.patch(pg+'/confirm-fetuses',headers=h,json={'fetus_count':2}).status_code==409
assert client.patch(pg+'/close',headers=h).status_code==200
assert client.put(pg,headers=h,json={'notes':'Blocked update'}).status_code==409
login('other');assert client.get(cp).status_code==404
assert client.put(cp,headers=h,json={'full_name':'Unauthorized'}).status_code==404
login('researcher');assert client.get(cp).status_code==403
login('clinician')
p=post('/api/v1/patients',{'full_name':'Synthetic QA Patient'})
g=post(f"/api/v1/patients/{p['id']}/pregnancies",{'fetus_count':1})
f=g['fetuses'][0]['id']
e=post('/api/v1/examinations',{'patient_id':p['id'],'pregnancy_id':g['id'],'fetus_id':f,'examination_date':date.today().isoformat()})
base=f"/api/v1/examinations/{e['id']}"
b=io.BytesIO();Image.new('L',(128,128),0).save(b,format='PNG')
r=client.post(base+'/automatic',headers=h,files={'file':('qa.png',b.getvalue(),'image/png')});assert r.status_code in (200,201),r.text
i=r.json()['image'];assert i['analysis_status']=='scale_unavailable',i;assert i['hc_mm'] is None
assert client.get(base).status_code==200
assert client.get(base+'/images/'+i['id']+'/original').status_code==200
review=f"/api/v1/reviews/{e['id']}/{i['id']}"
payload={'review_status':'corrected','clinician_hc_mm':100,'notes':'Synthetic test only','independently_verified':True,'image_revision':i['updated_at']}
queue='/api/v1/workflow/queue'
report=f"/api/v1/workflow/reports/{e['id']}"
assert get_json(queue, 'total')['total']==1
ov=get_json('/api/v1/dashboard/overview', 'pending_reviews', 'today_scans', 'saved_reports', 'recent_scans')
assert ov['pending_reviews']==1 and ov['today_scans']==1 and ov['saved_reports']==0 and ov['recent_scans'][0]['id']==e['id'],ov
assert client.get('/api/v1/staff/audit').status_code==403
assert client.post(report,headers=h).status_code==409
result=post(review,payload);assert result['latest']['clinician_hc_mm']==100
assert client.get(base).json()['images'][0]['hc_mm'] is None
assert len(client.get(review).json()['reviews'])==1
assert get_json(queue, 'total')['total']==0
r=client.post(report,headers=h);assert r.status_code==201,r.text
assert r.json()['reports'][0]['version']==1
assert client.post(report,headers=h).status_code==409
assert client.get(report).json()['reports'][0]['snapshot']['measurements'][0]['review']['clinician_hc_mm']==100
ov=get_json('/api/v1/dashboard/overview', 'pending_reviews', 'today_scans', 'saved_reports', 'recent_scans');assert ov['pending_reviews']==0 and ov['saved_reports']==1,ov
login('admin');assert client.post(report,headers=h).status_code==403
activity=client.get('/api/v1/staff/audit');assert activity.status_code==200 and activity.json()['total']>0,activity.text
assert all('resource_id' not in row for row in activity.json()['items'])
assert client.post(review,headers=h,json=payload).status_code==403
staff=post('/api/v1/staff',{'full_name':'New QA clinician','email':'new@example.invalid','password':'test-only-password-123','role':'clinician'})
assert 'password_hash' not in staff
assert all('password_hash' not in r for r in client.get('/api/v1/staff').json()['staff'])
assert client.patch('/api/v1/staff/'+staff['id']+'/status',headers=h,json={'active':False}).status_code==200
assert client.post('/api/v1/auth/login',headers=h,json={'email':'new@example.invalid','password':'test-only-password-123'}).status_code==401
login('admin');assert client.patch('/api/v1/staff/'+staff['id']+'/status',headers=h,json={'active':True}).status_code==200

login('other');assert client.get('/api/v1/dashboard/overview').json()['saved_reports']==0;assert get_json(queue, 'total')['total']==0;assert client.get(report).status_code==404;assert client.get(base).status_code==404;assert client.get(review).status_code==404;assert client.get('/api/v1/staff').status_code==403
login('researcher');assert client.get('/api/v1/examinations').status_code==403;assert client.get('/api/v1/studies').status_code==403
print('PASS: migration, login, CSRF, patient, pregnancy, scan, image upload, missing-scale safety, independent review, AI preservation, role and organization isolation')
# Custom policies are scoped to this organization; empty assignments revoke rather than restore defaults.
login('admin')
role=post('/api/v1/access/roles',{'name':'Read only QA','permissions':['clinical.read']})
assert client.put('/api/v1/access/users/'+staff['id'],headers=h,json={'role_ids':[role['id']]}).status_code==200
assert client.put('/api/v1/access/users/'+staff['id'],headers=h,json={'role_ids':['not-a-role']}).status_code==404
assert client.post('/api/v1/auth/login',headers=h,json={'email':'new@example.invalid','password':'test-only-password-123'}).status_code==200
assert client.get('/api/v1/auth/me').json()['permissions']==['clinical.read']
assert client.get('/api/v1/patients').status_code==200
assert client.post('/api/v1/patients',headers=h,json={}).status_code==403
assert client.get('/api/v1/access').status_code==403
inbox=client.get('/api/v1/notifications').json();assert inbox['unread']>=1,inbox
nid=inbox['items'][0]['id'];assert client.post('/api/v1/notifications/'+nid+'/read',headers=h).status_code==200
assert client.get('/api/v1/notifications').json()['items'][0]['read']
assert client.post('/api/v1/notifications/unknown/read',headers=h).status_code==404
assert client.post('/api/v1/notifications/read-all',headers=h).status_code==200
assert client.get('/api/v1/notifications').json()['unread']==0
login('admin');assert client.put('/api/v1/access/users/'+staff['id'],headers=h,json={'role_ids':[]}).status_code==200
assert client.post('/api/v1/auth/login',headers=h,json={'email':'new@example.invalid','password':'test-only-password-123'}).status_code==200
assert client.get('/api/v1/auth/me').json()['permissions']==[]
assert client.get('/api/v1/patients').status_code==403
assert client.get('/api/v1/dashboard/overview').status_code==403
login('other');assert client.post('/api/v1/notifications/'+nid+'/read',headers=h).status_code==404
print('PASS: custom role assignment, read-only API restriction, revocation, inbox read receipts and cross-organization notification denial')
assert client.post('/api/v1/assistant/answer',headers=h,json={'topic':'workload'}).status_code==200
assert client.get('/api/v1/backups').status_code==403
assert client.post('/api/v1/assistant/answer',headers=h,json={'topic':'unknown'}).status_code==422
