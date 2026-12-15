import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from backend.ai.reliability import holdout_member,reference_band_for_hash
from backend.modules.ultrasounds.examination_repository import measurement_metadata

class Eligibility(unittest.TestCase):
    def test_membership(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'outputs/dataset_splits/final_training_manifest.csv';p.parent.mkdir(parents=True)
            p.write_text('image_sha256,final_split\na,train\nb,holdout\nc,calibration\nd,holdout\nd,train\n')
            with patch('backend.ai.reliability.ROOT_DIR',Path(d)):
                self.assertTrue(holdout_member('b'))
                for h in ['a','c','d','unknown',None]: self.assertFalse(holdout_member(h))
                self.assertIsNone(reference_band_for_hash('a',.1,{'architecture':'CSM','checkpoint_sha256':'abc'}))
    def test_old_band_not_trusted(self):
        row={'sha256':'a','hc_mm':180.6,'pixel_size_mm':.1,'calibration_source':'HC18_REFERENCE','result_json':'{"model":"CSM-BASE","checkpoint_sha256":"abc","reference_error_band":{"absolute_error_bound_mm":5.7}}'}
        with patch('backend.ai.reliability.holdout_member',return_value=False):
            self.assertIsNone(measurement_metadata(row)['reference_error_band'])
