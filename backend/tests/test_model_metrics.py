"""Synthetic arrays are test fixtures only, never application measurements."""
import unittest
import numpy as np
from research.evaluation.metrics import segmentation_metrics


class ModelMetricTests(unittest.TestCase):
    def test_identical_masks(self):
        mask = np.zeros((12, 12), dtype=bool)
        mask[3:8, 3:8] = True
        self.assertEqual(segmentation_metrics(mask, mask, 0.2), {'dice': 1., 'iou': 1., 'hd95_mm': 0.})

    def test_empty_prediction(self):
        ref = np.ones((8, 8), dtype=bool)
        self.assertEqual(segmentation_metrics(np.zeros_like(ref), ref, 0.2), {'dice': 0., 'iou': 0., 'hd95_mm': None})

    def test_disjoint_points_in_physical_units(self):
        a = np.zeros((10, 10), dtype=bool)
        b = a.copy()
        a[2, 3] = True
        b[2, 8] = True
        result = segmentation_metrics(a, b, 0.2)
        self.assertEqual(result['dice'], 0.)
        self.assertAlmostEqual(result['hd95_mm'], 1.)

    def test_invalid_scale(self):
        with self.assertRaises(ValueError):
            segmentation_metrics(np.ones((3, 3)), np.ones((3, 3)), float('nan'))
