import os, tempfile, pathlib, io
test_directory = tempfile.TemporaryDirectory()
os.environ['FETALMETRICS_DB_PATH']=str(pathlib.Path(test_directory.name)/'test.db')
import torch, cv2, numpy as np
from backend.database.base import Base
from backend.database.connection import engine
from backend.database.session import SessionLocal
from backend.models import User, Organization
from backend.utils.password import hash_password
from research.models.small_unet import SmallUNet
from backend.ai import model_registry
from backend.modules.ultrasounds import repository,router
from backend.main import app
from fastapi.testclient import TestClient
Base.metadata.create_all(engine)
with SessionLocal() as db:
 org=Organization(name='Synthetic',code='TEST');db.add(org);db.flush();db.add(User(organization_id=org.id,full_name='Test admin',email='test@example.invalid',password_hash=hash_password('example-test-password-123'),role='admin'));db.commit()
with tempfile.TemporaryDirectory() as d:
 path=pathlib.Path(d);model_registry.CHECKPOINT=path/'test.pt';torch.save({'model_state_dict':SmallUNet().state_dict(),'image_size':192,'epoch':1},model_registry.CHECKPOINT)
 repository.STORAGE=path/'scans';router.STORAGE=repository.STORAGE
 with TestClient(app) as c:
  assert c.get('/health').status_code==200
  assert c.get('/api/v1/studies').status_code==401
  assert c.post('/api/v1/auth/login',json={'email':'test@example.invalid','password':'example-test-password-123'}).status_code==403
  h={'Origin':'http://localhost:3000'}
  res=c.post('/api/v1/auth/login',headers=h,json={'email':'test@example.invalid','password':'example-test-password-123'});assert res.status_code==200,res.text
  assert c.get('/api/v1/auth/me').status_code==200
  assert c.get('/api/v1/research/experiments').status_code==200
  res=c.post('/api/v1/studies',headers=h,json={'study_code':'TEST-001'});assert res.status_code==201,res.text
  id=res.json()['id'];assert c.get('/api/v1/studies').status_code==200
  _,img=cv2.imencode('.png',np.zeros((128,128),np.uint8));res=c.post(f'/api/v1/studies/{id}/analyze',headers=h,files={'file':('test.png',img.tobytes(),'image/png')},data={'pixel_size_mm':'0.2'});assert res.status_code==201,res.text
  print('Synthetic inference:',res.json()['status'])
  assert c.post('/api/v1/auth/logout',headers=h).status_code==200
  assert c.get('/api/v1/studies').status_code==401
engine.dispose()
test_directory.cleanup()
print('PASS: health, unauthenticated denial, CSRF denial, login, session, study create/list, research API, synthetic image inference, logout')
