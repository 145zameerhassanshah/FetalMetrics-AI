"""Research reference band, never an individualized confidence score."""
import csv
import hashlib
import json
import math
from backend.config.app import ROOT_DIR
from backend.ai.checkpoint import sha256_file
from backend.ai.calibration import index


def holdout_member(image_hash):
    # Positive membership, not merely absence from an exclusion list.
    try:
        with (ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv').open(encoding='utf-8-sig', newline='') as f:
            splits = {r['final_split'] for r in csv.DictReader(f) if r['image_sha256'] == image_hash}
        return splits == {'holdout'}
    except (OSError, KeyError, ValueError):
        return False


def reference_band(content, scale, state):
    return reference_band_for_hash(hashlib.sha256(content).hexdigest(), scale, state)


def reference_band_for_hash(image_hash, scale, state):
    digest = state.get('checkpoint_sha256')
    if not digest or state.get('architecture') != 'CSM' or state.get('code') == 'CSM-DUAL':
        return None
    # Only byte-identical HC18 files with their recorded physical scale qualify.
    if not holdout_member(image_hash) or index().get(image_hash, set()) != {scale}:
        return None
    try:
        path = ROOT_DIR/'outputs'/'reliability'/f'{digest}.json'
        band = json.loads(path.read_text(encoding='utf-8'))
        manifest = ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv'
        if (band['checkpoint_sha256'] != digest or band['manifest_sha256'] != sha256_file(manifest)
                or band['threshold'] != 0.5 or band['method'] != 'group_max_successful_v1'
                or image_hash in band['excluded_image_hashes']):
            return None
        bound = float(band['absolute_error_bound_mm'])
        if not math.isfinite(bound) or bound < 0 or band['successful_groups'] < 19:
            return None
        return {'absolute_error_bound_mm':bound,'successful_groups':band['successful_groups'],
                'failed_cases':band['failed_cases'],'calibration_cases':band['calibration_cases'],
                'nominal_coverage':0.95,'scope':'HC18 research reference; successful measurements only'}
    except (OSError, ValueError, KeyError, TypeError):
        return None
