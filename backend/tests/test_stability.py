import unittest
import cv2
import numpy as np
from backend.ai.stability import reflection_check
from backend.ai.geometry.ellipse import largest_ellipse, calculate_perimeter

class StabilityTests(unittest.TestCase):
    def test_same_ellipse(self):
        mask=np.zeros((128,192),np.uint8);cv2.ellipse(mask,((96.,64.),(80.,50.),0.),1,-1)
        primary=calculate_perimeter(largest_ellipse(mask),.2)
        result=reflection_check(mask,primary,.2,lambda x:x)
        self.assertEqual(result['status'],'measured')
        self.assertLess(result['difference_mm'],.01)
    def test_empty_repeat(self):
        mask=np.zeros((128,192),np.uint8)
        self.assertEqual(reflection_check(mask,100,.2,lambda x:x),{'status':'repeat_failed','difference_mm':None})
