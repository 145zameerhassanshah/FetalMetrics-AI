import unittest,tempfile,os,io,asyncio
from pathlib import Path
from unittest.mock import patch
import cv2,numpy as np,torch
from fastapi import UploadFile
from starlette.datastructures import Headers
from backend.ai import runtime
from backend.ai.model_registry import model_state
from backend.ai.inference.service import run_inference
from research.models.csm import CSM

class RuntimeTests(unittest.TestCase):
    def test_select_and_reject_smoke(self):
        torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'outputs/csm_base/best_csm.pt';p.parent.mkdir(parents=True)
            m=root/'outputs/dataset_splits/final_training_manifest.csv';m.parent.mkdir();m.write_text('synthetic')
            c=dict(architecture='CSM',variant='base',smoke=False,training_cases=587,validation_cases=79,input_width=192,input_height=128,preserve_aspect=False,epoch=5,manifest_sha256=runtime.sha256_file(m),model_state_dict=CSM().state_dict())
            torch.save(c,p)
            with patch.object(runtime,'ROOT_DIR',root),patch.dict(os.environ,{'FM_MODEL':'CSM-BASE'}):
                state=runtime.load_runtime();self.assertEqual(state['code'],'CSM-BASE')
                model_state.update(state)
                try:
                    content=cv2.imencode('.png',np.zeros((128,192),np.uint8))[1].tobytes()
                    f=UploadFile(io.BytesIO(content),filename='test.png',headers=Headers({'content-type':'image/png'}))
                    result=asyncio.run(run_inference(f,.2));self.assertEqual(result['model'],'CSM-BASE');self.assertFalse(result['clinical_use']);self.assertTrue(result['review_required'])
                finally: model_state.clear()
                c['smoke']=True;torch.save(c,p)
                with self.assertRaises(ValueError):runtime.load_runtime()
