"""Freeze a CSM checkpoint; estimate group-level reference error on calibration only."""
import argparse
import json
import math
from pathlib import Path
from datetime import datetime, timezone
import torch
import pandas as pd
from backend.config.app import ROOT_DIR
from backend.ai.checkpoint import sha256_file
from research.models.csm import CSM
from research.evaluation.csm_predict import predict
from research.evaluation.checkpoint_evaluation import checked_manifest, evaluate


def group_bound(errors):
    values = sorted(float(x) for x in errors)
    k = math.ceil((len(values)+1)*0.95)
    if k > len(values):
        raise ValueError('Too few successful independent calibration groups for a finite 95% bound.')
    return values[k-1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--confirm-frozen',action='store_true')
    a=p.parse_args()
    if not a.confirm_frozen: p.error('Choose the final model and freeze its method before calibration.')
    torch.set_num_threads(1)
    manifest=ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv'
    frame=checked_manifest(manifest)
    digest=sha256_file(a.checkpoint)
    c=torch.load(a.checkpoint,map_location='cpu',weights_only=True)
    if c.get('architecture')!='CSM' or c.get('smoke') is not False or c.get('manifest_sha256')!=sha256_file(manifest):
        raise ValueError('Not an eligible full CSM checkpoint.')
    def loader(path):
        m=CSM();m.load_state_dict(c['model_state_dict'],strict=True);m.eval()
        if not all(torch.isfinite(t).all() for t in m.state_dict().values()): raise ValueError('Nonfinite weights')
        return m,[192,128],c['epoch']
    out=ROOT_DIR/'outputs/frozen_evaluation'/('csm_calibration_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    metrics=evaluate(manifest,'calibration',out,checkpoint=a.checkpoint,loader=loader,predictor=lambda m,i:predict(m,i,c['preserve_aspect']))
    rows=pd.read_csv(out/'predictions.csv').merge(frame[['filename','subject_group']],on='filename',validate='one_to_one')
    # Exclude entire groups with failures; report exclusions explicitly.
    bad=set(rows.loc[rows.status!='ok','subject_group'])
    good=rows.loc[~rows.subject_group.isin(bad)]
    errors=good.groupby('subject_group').absolute_error_mm.max().dropna()
    band={'method':'group_max_successful_v1','checkpoint_sha256':digest,'manifest_sha256':sha256_file(manifest),
          'threshold':0.5,'nominal_coverage':0.95,'absolute_error_bound_mm':group_bound(errors),
          'successful_groups':len(errors),'excluded_groups':len(bad),'calibration_cases':len(rows),
          'failed_cases':metrics['failed_measurements'],'excluded_image_hashes':frame.loc[frame.final_split!='holdout','image_sha256'].tolist()}
    dest=ROOT_DIR/'outputs/reliability'/f'{digest}.json';dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x',encoding='utf-8') as f: json.dump(band,f,indent=2,allow_nan=False)
    print('Saved:',dest,'Reference error band:',band['absolute_error_bound_mm'],'mm; successful groups:',len(errors),'excluded groups:',len(bad))
if __name__=='__main__':main()
