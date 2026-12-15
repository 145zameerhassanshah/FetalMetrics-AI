"""Deterministic technical checks, not clinical image-quality classification."""
import cv2
import numpy as np


def technical_quality(image, mask, ellipse):
    flags = []
    if float(np.std(image)) < 8:
        flags.append('Low grayscale variation')
    binary = (mask > 0).astype(np.uint8)
    if ellipse is None or not binary.any():
        flags.append('No measurable head outline')
    else:
        n, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
        largest = int(stats[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
        if largest / max(1, int(binary.sum())) < 0.90:
            flags.append('Multiple substantial outline regions')
        if binary[0].any() or binary[-1].any() or binary[:, 0].any() or binary[:, -1].any():
            flags.append('Outline touches image boundary')
        fitted = np.zeros_like(binary)
        cv2.ellipse(fitted, ellipse, 1, -1)
        overlap = 2 * int((binary & fitted).sum()) / max(1, int(binary.sum()+fitted.sum()))
        if overlap < 0.90:
            flags.append('Outline differs from fitted ellipse')
    return {'status': 'check_required' if flags else 'no_flags', 'flags': flags}
