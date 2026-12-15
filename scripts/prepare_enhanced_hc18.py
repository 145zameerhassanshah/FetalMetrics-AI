"""Derive development annotations only; do not expose calibration or holdout labels."""
from pathlib import Path
import pandas as pd
from research.evaluation.checkpoint_evaluation import checked_manifest
from research.datasets.hc18 import reference
from backend.ai.geometry.ellipse import calculate_perimeter
from backend.config.app import ROOT_DIR

def main():
    manifest=ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv'
    frame=checked_manifest(manifest)
    rows=frame[((frame.final_split=='train') & (frame.use_for_training.astype(str).str.lower()=='true')) | (frame.final_split=='validation')]
    records=[]
    for r in rows.to_dict('records'):
        image,mask,e,scale,hc=reference(r)
        records.append(dict(filename=r['filename'],split=r['final_split'],subject_group=r['subject_group'],center_x=e[0][0],center_y=e[0][1],major_axis_px=max(e[1]),minor_axis_px=min(e[1]),opencv_ellipse_angle_deg=e[2],reference_hc_mm=hc,pixel_size_mm=scale,derived_hc_mm=calculate_perimeter(e,scale),mask_area_px=int(mask.sum()),image_width=image.shape[1],image_height=image.shape[0]))
    out=ROOT_DIR/'outputs/enhanced_hc18';out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(records).to_csv(out/'development_geometry.csv',index=False)
    print(f'PASS: {len(records)} development annotations saved; no images copied. {out}')
if __name__=='__main__': main()
