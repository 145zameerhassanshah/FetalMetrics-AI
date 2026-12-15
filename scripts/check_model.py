"""Verify the installed trained model and optionally run one original calibrated HC18 image."""
import argparse
import asyncio
import io
import json
from pathlib import Path
from fastapi import UploadFile
from starlette.datastructures import Headers
from backend.ai.config import CHECKPOINT, MAX_UPLOAD_BYTES
from backend.ai.checkpoint import load_checkpoint, sha256_file
from backend.ai.calibration import resolve_scale
from backend.ai.inference.service import run_inference
from backend.ai.model_registry import model_state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, help='Original local HC18 PNG, not an arbitrary clinical scan')
    args = parser.parse_args()
    model, size, epoch = load_checkpoint(CHECKPOINT)
    print(json.dumps({'checkpoint': CHECKPOINT.name, 'sha256': sha256_file(CHECKPOINT),
                      'parameters': sum(p.numel() for p in model.parameters()),
                      'input_size': size, 'epoch': epoch, 'device': 'cpu'}, indent=2))
    if args.image:
        if args.image.stat().st_size > MAX_UPLOAD_BYTES:
            raise ValueError('Image exceeds upload limit.')
        content = args.image.read_bytes()
        scale = resolve_scale(content)
        upload = UploadFile(io.BytesIO(content), filename=args.image.name,
                            headers=Headers({'content-type': 'image/png'}))
        model_state.update(model=model, image_size=size, epoch=epoch)
        try:
            result = asyncio.run(run_inference(upload, scale))
            result.pop('overlay_base64', None)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0 if result['hc_mm'] is not None else 1
        finally:
            model_state.clear()
    print('PASS: trained checkpoint loaded. Image inference not requested.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
