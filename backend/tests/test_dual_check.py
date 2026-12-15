import unittest
from backend.ai.dual_check import decide
class DualTests(unittest.TestCase):
    def check(self,a,b,d=0,overlap=.99,flags=None):
        return decide(a,b,{'flags':flags or []},{'flags':[]},{'status':'measured','difference_mm':d},{'status':'measured','difference_mm':0},overlap)
    def test_agree(self): self.assertEqual(self.check(100,101)['status'],'checks_passed')
    def test_failed(self): self.assertEqual(self.check(None,158)['status'],'withheld')
    def test_small_disagreement(self): self.assertEqual(self.check(51.442,55.945)['status'],'withheld')
    def test_reflection(self): self.assertEqual(self.check(100,100,10)['status'],'withheld')
    def test_overlap(self): self.assertEqual(self.check(100,100,overlap=.5)['status'],'withheld')
    def test_flags(self): self.assertEqual(self.check(100,100,flags=['boundary'])['status'],'withheld')

class InferenceTests(unittest.TestCase):
    def test_sequential_inference_withholding(self):
        import asyncio,io,cv2,numpy as np
        from unittest.mock import patch
        from fastapi import UploadFile
        from starlette.datastructures import Headers
        from backend.ai.model_registry import model_state
        from backend.ai.inference.service import run_inference
        from backend.ai import dual_check
        image=np.tile(np.arange(192,dtype=np.uint8),(128,1))
        mask=np.zeros_like(image);cv2.ellipse(mask,((96.,64.),(80.,50.),0.),1,-1)
        primary={'model':'a','preserve_aspect':False,'checkpoint_sha256':'a','code':'CSM-DUAL','architecture':'CSM','epoch':5,'image_size':[192,128]}
        secondary={'model':'b','preserve_aspect':True,'checkpoint_sha256':'b'}
        model_state.update({**primary,'secondary':secondary})
        try:
            for fail in (False,True):
                def pred(model,im,preserve):
                    return np.zeros_like(mask) if model=='b' and fail else mask.copy()
                with patch('research.evaluation.csm_predict.predict',side_effect=pred),patch.object(dual_check,'predict',side_effect=pred):
                    f=UploadFile(io.BytesIO(cv2.imencode('.png',image)[1].tobytes()),filename='test.png',headers=Headers({'content-type':'image/png'}))
                    result=asyncio.run(run_inference(f,.2))
                    self.assertEqual(result['status'],'measurement_failed' if fail else 'experimental_result')
                    self.assertEqual(result['hc_mm'] is None,fail)
                    self.assertIsNone(result['reference_error_band'])
        finally: model_state.clear()
