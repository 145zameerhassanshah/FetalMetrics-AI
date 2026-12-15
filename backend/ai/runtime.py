"""Explicit model selection; no silent fallback or training during inference."""
import os
from pathlib import Path
import torch
from backend.config.app import ROOT_DIR
from backend.ai.config import CHECKPOINT
from backend.ai.checkpoint import load_checkpoint, sha256_file


def load_runtime(code=None):
    code=(code or os.environ.get('FM_MODEL','CSM-BASE')).strip().upper()
    if code == 'CSM-DUAL':
        primary = load_runtime('CSM-BASE')
        secondary = load_runtime('CSM-ENHANCED')
        return {**primary, 'code': code, 'secondary': secondary}
    if code=='B1':
        model,size,epoch=load_checkpoint(CHECKPOINT)
        return dict(model=model,image_size=size,epoch=epoch,code=code,architecture='SmallUNet',checkpoint_sha256=sha256_file(CHECKPOINT))
    variants={'CSM-BASE':'base','CSM-ENHANCED':'enhanced','CSM-GEO':'geo'}
    if code not in variants: raise ValueError('Unknown FM_MODEL: '+code)
    variant=variants[code]
    path=ROOT_DIR/'outputs'/('csm_'+variant)/'best_csm.pt'
    c=torch.load(path,map_location='cpu',weights_only=True)
    if (c.get('architecture')!='CSM' or c.get('variant')!=variant or c.get('smoke') is not False or c.get('training_cases')!=587 or c.get('validation_cases')!=79 or c.get('input_width')!=192 or c.get('input_height')!=128 or c.get('preserve_aspect')!=(variant!='base') or type(c.get('epoch')) is not int or c['epoch']<1):
        raise ValueError('Invalid or incompatible CSM checkpoint')
    manifest=ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv'
    if c.get('manifest_sha256')!=sha256_file(manifest): raise ValueError('CSM manifest mismatch')
    from research.models.csm import CSM
    model=CSM();model.load_state_dict(c['model_state_dict'],strict=True)
    if not all(torch.isfinite(t).all() for t in model.state_dict().values()): raise ValueError('Nonfinite CSM weights')
    model.eval()
    return dict(model=model,image_size=[192,128],epoch=c['epoch'],code=code,architecture='CSM',preserve_aspect=c['preserve_aspect'],checkpoint_sha256=sha256_file(path))
