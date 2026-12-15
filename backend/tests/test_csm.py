"""Synthetic software tests only; no model accuracy claim."""
import unittest
import numpy as np
import torch
from research.models.csm import CSM
from research.datasets.hc18 import transform,restore
from research.training.csm_loss import loss
from research.evaluation.csm_predict import predict

class CSMTests(unittest.TestCase):
    def test_cpu_forward_backward(self):
        torch.set_num_threads(2)
        m=CSM(); x=torch.rand(2,1,128,192); y=(torch.rand_like(x)>.5).float()
        outputs=m(x)
        self.assertEqual([tuple(o.shape) for o in outputs],[(2,1,16,24),(2,1,16,24),(2,1,32,48)])
        for enhanced in (False,True):
            m.zero_grad(); l=loss(m(x),y,enhanced); self.assertTrue(torch.isfinite(l));l.backward()
            self.assertTrue(all(torch.isfinite(p.grad).all() for p in m.parameters() if p.grad is not None))
        m.eval();self.assertEqual(predict(m,np.zeros((540,800),np.uint8),True).shape,(540,800))
    def test_reversible_canvas(self):
        for shape in ((540,800),(800,540),(192,128)):
            canvas,mapping=transform(np.full(shape,1,np.uint8),preserve=True)
            out=restore(canvas.astype(np.float32),mapping)
            self.assertEqual(out.shape,shape);self.assertTrue(np.allclose(out,1))
