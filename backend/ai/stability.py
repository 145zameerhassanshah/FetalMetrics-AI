"""Paired horizontal reflection check; not an estimated absolute error."""
import math
import numpy as np
from backend.ai.geometry.ellipse import largest_ellipse, calculate_perimeter


def reflection_check(image, primary_hc, scale, predictor):
    mask = predictor(np.ascontiguousarray(image[:, ::-1]))
    ellipse = largest_ellipse(mask)
    if ellipse is None or not np.isfinite([*ellipse[0], *ellipse[1], ellipse[2]]).all() or min(ellipse[1]) <= 0:
        return {'status': 'repeat_failed', 'difference_mm': None}
    repeat = calculate_perimeter(ellipse, scale)
    if not math.isfinite(repeat) or repeat <= 0:
        return {'status': 'repeat_failed', 'difference_mm': None}
    return {'status': 'measured', 'difference_mm': round(abs(repeat-primary_hc), 3)}
