"""Calibration from byte-identical, locally verified HC18 originals only."""
import csv
import hashlib
import math
from functools import lru_cache
from pathlib import Path
from fastapi import HTTPException
from backend.config.app import ROOT_DIR

@lru_cache(maxsize=1)
def index():
    root = ROOT_DIR / 'data' / 'raw'
    result = {}
    for folder, table in [('training_set','training_set_pixel_size_and_HC.csv'), ('test_set','test_set_pixel_size.csv')]:
        source = root / table
        if not source.is_file():
            continue
        paths = {}
        for p in (root / folder).rglob('*.png'):
            if not p.stem.endswith('_Annotation'):
                paths.setdefault(p.name, []).append(p)
        with source.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                try:
                    scale = float(row['pixel size(mm)'])
                    name = row['filename'].strip()
                except (KeyError, ValueError, TypeError):
                    continue
                if not math.isfinite(scale) or scale <= 0:
                    continue
                for p in paths.get(name, []):
                    digest = hashlib.sha256(p.read_bytes()).hexdigest()
                    result.setdefault(digest, set()).add(scale)
    return result

def resolve_scale(content: bytes) -> float:
    values = index().get(hashlib.sha256(content).hexdigest(), set())
    if len(values) != 1:
        raise HTTPException(422, 'Measurement scale unavailable. Upload an original supported ultrasound image. No measurement was saved.')
    return next(iter(values))
