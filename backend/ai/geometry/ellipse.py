import cv2
import numpy as np

def calculate_perimeter(ellipse, pixel_size):

    axes = ellipse[1]

    a = max(axes) * pixel_size / 2.0
    b = min(axes) * pixel_size / 2.0

    if a <= 0 or b <= 0:
        raise ValueError(
            "Invalid ellipse axes"
        )

    h = ((a - b) / (a + b)) ** 2

    circumference = (
        np.pi
        * (a + b)
        * (
            1
            + (3 * h)
            / (10 + np.sqrt(4 - 3 * h))
        )
    )

    return float(circumference)

def largest_ellipse(binary):

    n, labels, stats, _ = (
        cv2.connectedComponentsWithStats(
            binary.astype(np.uint8),
            connectivity=8,
        )
    )

    if n <= 1:
        return None

    largest_idx = 1 + np.argmax(
        stats[1:, cv2.CC_STAT_AREA]
    )

    component = (
        labels == largest_idx
    ).astype(np.uint8)

    contours, _ = cv2.findContours(
        component,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_NONE,
    )

    if not contours:
        return None

    contour = max(
        contours,
        key=cv2.contourArea,
    )

    if len(contour) < 5:
        return None

    return cv2.fitEllipse(contour)
