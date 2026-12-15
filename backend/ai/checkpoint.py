"""Load the actual CPU SmallUNet checkpoint; never substitute untrained weights."""
from pathlib import Path
import hashlib
import torch
from research.models.small_unet import SmallUNet


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load_checkpoint(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f'Trained checkpoint missing: {path}')
    checkpoint = torch.load(path, map_location='cpu', weights_only=True)
    if not isinstance(checkpoint, dict):
        raise ValueError('Invalid checkpoint format.')
    size = checkpoint['image_size']
    epoch = checkpoint['epoch']
    if type(size) is not int or size < 32 or size > 1024 or size % 4:
        raise ValueError('Invalid checkpoint input dimensions.')
    if type(epoch) is not int or epoch < 1:
        raise ValueError('Invalid checkpoint epoch.')
    model = SmallUNet()
    model.load_state_dict(checkpoint['model_state_dict'], strict=True)
    if not all(torch.isfinite(p).all().item() for p in model.parameters()):
        raise ValueError('Checkpoint contains nonfinite parameters.')
    model.eval()
    return model, size, epoch
