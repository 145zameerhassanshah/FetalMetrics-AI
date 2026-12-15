"""Evaluate frozen screening policy, counting withheld scans rather than hiding failures."""
import argparse, csv, json, math
from datetime import datetime, timezone
import numpy as np
import torch
from backend.ai.runtime import load_runtime
from backend.ai.dual_check import assess, POLICY, MAX_DELTA_MM, MAX_RELATIVE_DELTA, MIN_OVERLAP
from backend.config.app import ROOT_DIR
from research.evaluation.checkpoint_evaluation import checked_manifest, grayscale, resolve


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--split', choices=['validation','calibration','holdout'], default='validation')
    p.add_argument('--confirm-frozen',action='store_true'); a=p.parse_args()
    if a.split!='validation' and not a.confirm_frozen: p.error('Freeze policy and models first')
    torch.set_num_threads(1)
    state=load_runtime('CSM-DUAL')
    frame=checked_manifest(ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv')
    rows=frame[frame.final_split==a.split].to_dict('records'); results=[]
    for i,r in enumerate(rows,1):
        truth=float(r['head circumference (mm)']); scale=float(r['pixel size(mm)'])
        check,base,enhanced,_=assess(grayscale(resolve(r['image_path'])),scale,state,state['secondary'])
        accepted=check['status']=='checks_passed'; error=abs(base-truth) if accepted else None
        results.append(dict(filename=r['filename'],subject_group=r['subject_group'],reference_hc_mm=truth,base_hc_mm=base,enhanced_hc_mm=enhanced,status=check['status'],difference_mm=check['difference_mm'],mask_overlap=check['mask_overlap'],absolute_error_mm=error,reasons='; '.join(check['reasons'])))
        print(f'{i}/{len(rows)} {r["filename"]}: {check["status"]}',flush=True)
    errs=[r['absolute_error_mm'] for r in results if r['absolute_error_mm'] is not None]
    summary=dict(policy=POLICY,split=a.split,primary_checkpoint=state['checkpoint_sha256'],secondary_checkpoint=state['secondary']['checkpoint_sha256'],limits=dict(max_mm=MAX_DELTA_MM,max_relative=MAX_RELATIVE_DELTA,min_overlap=MIN_OVERLAP),total=len(rows),displayed=len(errs),withheld=len(rows)-len(errs),coverage=len(errs)/len(rows),mae_displayed_mm=float(np.mean(errs)) if errs else None,p95_displayed_mm=float(np.percentile(errs,95)) if errs else None,max_displayed_mm=max(errs) if errs else None,displayed_errors_over_10mm=sum(e>10 for e in errs),note='Provisional policy; holdout case 002_HC previously inspected; not clinical validation.')
    out=ROOT_DIR/'outputs'/'dual_evaluation'/datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    with (out/'predictions.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    (out/'metrics.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
