import unittest
from types import SimpleNamespace
from fastapi import HTTPException
from backend.ai.ruler_calibration import RulerCalibration, resolve_ruler

class RulerTests(unittest.TestCase):
    def setUp(self):
        self.image={'image_width':800,'image_height':540,'analysis_status':'scale_unavailable','updated_at':10,'sha256':'a'*64}
        self.user=SimpleNamespace(role='clinician',permissions=['reviews.write'],id='test')
        self.data={'start':{'x':20,'y':20},'end':{'x':20,'y':120},'distance_mm':20,'original_ruler_confirmed':True,'equal_axes_confirmed':True,'image_revision':10}
    def test_physical_scale(self):
        r=resolve_ruler(RulerCalibration(**self.data),self.image,self.user)
        self.assertAlmostEqual(r['pixel_size_mm'],.2)
        self.assertEqual(r['details']['image_sha256'],self.image['sha256'])
    def test_reject_invalid_and_stale(self):
        for d in ({'end':{'x':900,'y':20}},{'end':{'x':20,'y':25}},{'image_revision':9}):
            with self.assertRaises(HTTPException):resolve_ruler(RulerCalibration(**{**self.data,**d}),self.image,self.user)
        with self.assertRaises(HTTPException):resolve_ruler(RulerCalibration(**self.data),self.image,SimpleNamespace(role='admin',permissions=['reviews.write'],id='test'))
    def test_requires_attestation(self):
        with self.assertRaises(ValueError):RulerCalibration(**{**self.data,'equal_axes_confirmed':False})
