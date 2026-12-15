import unittest
from unittest.mock import patch
import numpy as np
import cv2
from backend.ai.quality import technical_quality
from backend.ai.reliability import reference_band
from scripts.calibrate_csm import group_bound

class QualityTests(unittest.TestCase):
    def test_empty(self):
        a=np.zeros((128,192),np.uint8)
        self.assertEqual(technical_quality(a,a,None)['status'],'check_required')
    def test_ellipse(self):
        a=np.tile(np.arange(192,dtype=np.uint8),(128,1)); m=np.zeros_like(a)
        e=((96.,64.),(80.,50.),0.)
        cv2.ellipse(m,e,1,-1)
        self.assertEqual(technical_quality(a,m,e)['status'],'no_flags')
        m[:,0]=1
        self.assertIn('Outline touches image boundary',technical_quality(a,m,e)['flags'])
    def test_bound(self):
        self.assertEqual(group_bound(range(1,20)),19)
        with self.assertRaises(ValueError): group_bound(range(18))
    def test_missing_band(self):
        self.assertIsNone(reference_band(b'unknown',.1,{'architecture':'SmallUNet'}))
        with patch('backend.ai.reliability.index',return_value={}):
            self.assertIsNone(reference_band(b'unknown',.1,{'architecture':'CSM','checkpoint_sha256':'abc'}))
