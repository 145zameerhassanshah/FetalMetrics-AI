"""Conservative experimental screening, not calibrated confidence or diagnosis."""
import math
import cv2
import numpy as np
from backend.ai.geometry.ellipse import largest_ellipse, calculate_perimeter
from backend.ai.quality import technical_quality
from backend.ai.stability import reflection_check
from research.evaluation.csm_predict import predict

POLICY = 'dual_screen_v1'
# Provisional engineering limits, not clinical acceptance standards.
MAX_DELTA_MM = 5.0
MAX_RELATIVE_DELTA = .05
MIN_OVERLAP = .90


def inspect(image, mask, scale, state):
    ellipse = largest_ellipse(mask)
    quality = technical_quality(image, mask, ellipse)
    hc = None
    if ellipse is not None and np.isfinite([*ellipse[0], *ellipse[1], ellipse[2]]).all() and min(ellipse[1]) > 0:
        hc = calculate_perimeter(ellipse, scale)
        if not math.isfinite(hc) or hc <= 0:
            hc = None
    repeat = {'status': 'repeat_failed', 'difference_mm': None}
    if hc is not None:
        repeat = reflection_check(image, hc, scale, lambda i: predict(state['model'], i, state['preserve_aspect']))
    return hc, quality, repeat


def decide(a, b, qa, qb, ra, rb, overlap):
    reasons = []
    valid = all(v is not None and math.isfinite(v) and v > 0 for v in (a,b))
    delta = abs(a-b) if valid else None
    limit = min(MAX_DELTA_MM, MAX_RELATIVE_DELTA*min(a,b)) if valid else None
    if not valid: reasons.append('One or both models could not measure the head')
    if qa.get('flags') or qb.get('flags'): reasons.append('An outline requires inspection')
    if valid and delta > limit: reasons.append('Model measurements disagree')
    if overlap is None or not math.isfinite(overlap) or overlap < MIN_OVERLAP: reasons.append('Model outlines disagree')
    for label, hc, repeat in [('Primary',a,ra),('Secondary',b,rb)]:
        d = repeat.get('difference_mm')
        if hc is None or repeat.get('status') != 'measured' or d is None or not math.isfinite(d) or d > min(MAX_DELTA_MM, MAX_RELATIVE_DELTA*hc):
            reasons.append(label+' repeat measurement is unavailable or inconsistent')
    return {'policy':POLICY,'status':'withheld' if reasons else 'checks_passed', 'difference_mm':None if delta is None else round(delta,3), 'mask_overlap':overlap, 'reasons':reasons}


def assess(image, scale, primary, secondary, primary_mask=None):
    a_mask = predict(primary['model'],image,primary['preserve_aspect']) if primary_mask is None else primary_mask
    b_mask = predict(secondary['model'],image,secondary['preserve_aspect'])
    a,qa,ra = inspect(image,a_mask,scale,primary)
    b,qb,rb = inspect(image,b_mask,scale,secondary)
    aa=a_mask>0; bb=b_mask>0
    den=int(aa.sum())+int(bb.sum())
    overlap=2*int((aa&bb).sum())/den if den else None
    result=decide(a,b,qa,qb,ra,rb,overlap)
    result.update(primary_checkpoint=primary['checkpoint_sha256'],secondary_checkpoint=secondary['checkpoint_sha256'])
    return result, a, b, ra
