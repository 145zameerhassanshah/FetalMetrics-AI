"""Read-only case audit: compare saved results and fresh runtime inference against reference."""
import argparse, asyncio, csv, hashlib, io, json, os, sqlite3
from pathlib import Path
import torch
from fastapi import UploadFile
from starlette.datastructures import Headers
from backend.config.app import ROOT_DIR
from backend.config.database import database_config
from backend.ai.calibration import resolve_scale
from backend.ai.model_registry import model_state
from backend.ai.runtime import load_runtime
from backend.ai.inference.service import run_inference


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--filename', default='025_HC.png')
    a=p.parse_args(); torch.set_num_threads(1)
    with (ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv').open(encoding='utf-8-sig', newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['filename']==a.filename]
    if len(rows)!=1: raise ValueError('Expected one exact manifest filename')
    row=rows[0]; path=ROOT_DIR/Path(row['image_path'].replace('\\','/')); content=path.read_bytes()
    digest=hashlib.sha256(content).hexdigest()
    if digest!=row['image_sha256']: raise ValueError('Original image hash differs from manifest')
    scale=resolve_scale(content); ref=float(row['head circumference (mm)'])
    print(json.dumps(dict(filename=a.filename,split=row['final_split'],image_sha256=digest,reference_hc_mm=ref,manifest_scale=float(row['pixel size(mm)']),runtime_scale=scale),indent=2))
    if abs(scale-float(row['pixel size(mm)']))>1e-10: raise ValueError('Runtime scale differs from manifest; stop')
    db=database_config.DATABASE_PATH
    if db.is_file():
        with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as con:
            con.row_factory=sqlite3.Row
            for record in con.execute('SELECT original_filename,sha256,hc_mm,pixel_size_mm,model_code,result_json FROM examination_images WHERE original_filename=?',(a.filename,)):
                d=dict(record); result=json.loads(d.pop('result_json') or '{}'); d['same_image']=d.pop('sha256')==digest; d['checkpoint_sha256']=result.get('checkpoint_sha256');d['checkpoint_epoch']=result.get('checkpoint_epoch'); d['saved_band']=result.get('reference_error_band'); print('SAVED',json.dumps(d))
    for code,folder in [('CSM-BASE','csm_base'),('CSM-ENHANCED','csm_enhanced')]:
        if not (ROOT_DIR/'outputs'/folder/'best_csm.pt').is_file(): continue
        os.environ['FM_MODEL']=code
        try:
            model_state.update(load_runtime())
            upload=UploadFile(io.BytesIO(content),filename=a.filename,headers=Headers({'content-type':'image/png'}))
            result=asyncio.run(run_inference(upload,scale)); result.pop('overlay_base64',None)
            hc=result.get('hc_mm'); result['absolute_error_mm']=None if hc is None else round(abs(hc-ref),3)
            print('FRESH',json.dumps(result,indent=2,allow_nan=False))
        finally: model_state.clear()

if __name__=='__main__': main()
