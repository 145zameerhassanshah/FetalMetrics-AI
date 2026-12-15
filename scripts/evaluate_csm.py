"""Evaluate a trained CSM using exactly the existing B1 measurement metrics."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
import torch
from backend.config.app import ROOT_DIR
from backend.ai.checkpoint import sha256_file
from research.models.csm import CSM
from research.evaluation.csm_predict import predict
from research.evaluation.checkpoint_evaluation import evaluate


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--split',choices=['validation','calibration','holdout'],default='validation');p.add_argument('--confirm-frozen',action='store_true');a=p.parse_args()
    if a.split!='validation' and not a.confirm_frozen: p.error('Freeze model and method before calibration or holdout; use --confirm-frozen')
    torch.set_num_threads(2)
    manifest=ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv'
    c=torch.load(a.checkpoint,map_location='cpu',weights_only=True)
    if c.get('architecture')!='CSM' or c.get('smoke') or c.get('manifest_sha256')!=sha256_file(manifest): raise ValueError('Invalid CSM checkpoint, smoke run, or different manifest')
    def loader(path):
        model=CSM();model.load_state_dict(c['model_state_dict'],strict=True);model.eval()
        if not all(torch.isfinite(t).all() for t in model.state_dict().values()): raise ValueError('Nonfinite checkpoint')
        return model,[192,128],c['epoch']
    out=ROOT_DIR/'outputs'/'frozen_evaluation'/('csm_'+a.split+'_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    evaluate(manifest,a.split,out,checkpoint=a.checkpoint,loader=loader,predictor=lambda m,i:predict(m,i,c['preserve_aspect']))
if __name__=='__main__':main()
