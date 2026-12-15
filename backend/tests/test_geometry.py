import math
import unittest
import cv2
import numpy as np
from backend.ai.geometry.ellipse import calculate_perimeter,largest_ellipse
from backend.modules.ultrasounds.examination_service import positive_number

class GeometryTests(unittest.TestCase):
    def test_circle_perimeter(self):
        self.assertAlmostEqual(calculate_perimeter(((0,0),(100,100),0),.2),20*math.pi,places=7)
    def test_empty_mask(self):
        self.assertIsNone(largest_ellipse(np.zeros((128,128),dtype=np.uint8)))
    def test_synthetic_ellipse_fit(self):
        image=np.zeros((128,128),dtype=np.uint8);cv2.ellipse(image,(64,64),(30,20),0,0,360,1,-1)
        axes=sorted(largest_ellipse(image)[1]);self.assertAlmostEqual(axes[0],40,delta=2);self.assertAlmostEqual(axes[1],60,delta=2)
    def test_invalid_numeric_values(self):
        for value in (None,True,0,-1,float('inf'),float('nan'),'invalid'):
            self.assertIsNone(positive_number(value))
