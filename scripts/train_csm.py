"""CPU CSM experiments on frozen HC18 splits. Never overwrite B1."""
import argparse,json,random,time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader,WeightedRandomSampler
from backend.config.app import ROOT_DIR
from backend.ai.checkpoint import sha256_file
from backend.ai.geometry.ellipse import largest_ellipse,calculate_perimeter
from research.evaluation.checkpoint_evaluation import checked_manifest
from research.datasets.hc18 import HC18,reference
from research.models.csm import CSM
from research.training.csm_loss import loss
from research.evaluation.csm_predict import predict


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',choices=['base','geo','enhanced'],default='base')
    p.add_argument('--epochs',type=int,default=10);p.add_argument('--batch-size',type=int,default=2)
    p.add_argument('--patience',type=int,default=5);p.add_argument('--threads',type=int,default=2)
    p.add_argument('--out',type=Path);p.add_argument('--smoke',action='store_true')
    a=p.parse_args()
    if min(a.epochs,a.batch_size,a.patience,a.threads)<1: p.error('positive settings required')
    torch.set_num_threads(a.threads);random.seed(42);np.random.seed(42);torch.manual_seed(42)
    manifest=ROOT_DIR/'outputs/dataset_splits/final_training_manifest.csv';frame=checked_manifest(manifest)
    train=frame[(frame.final_split=='train') & (frame.use_for_training.astype(str).str.lower()=='true')]
    val=frame[frame.final_split=='validation']
    if a.smoke: train=train.head(4);val=val.head(2);a.epochs=1
    enhanced=a.variant=='enhanced';preserve=a.variant!='base'
    sampler=None
    if enhanced:
        bins=pd.cut(train['head circumference (mm)'],[0,100,200,300,float('inf')],right=False,labels=False)
        if bins.isna().any(): raise ValueError('Invalid size bins')
        counts=bins.value_counts();sampler=WeightedRandomSampler([1/counts[b] for b in bins],len(train),replacement=True,generator=torch.Generator().manual_seed(42))
    dl=DataLoader(HC18(train,preserve,enhanced),batch_size=a.batch_size,shuffle=sampler is None,sampler=sampler,num_workers=0,generator=torch.Generator().manual_seed(42))
    out=a.out or ROOT_DIR/'outputs'/('csm_'+a.variant+('_smoke' if a.smoke else ''))
    out.mkdir(parents=True,exist_ok=False)
    model=CSM();opt=torch.optim.Adam(model.parameters(),lr=.001)
    meta=dict(architecture='CSM',variant=a.variant,preserve_aspect=preserve,manifest_sha256=sha256_file(manifest),smoke=a.smoke,seed=42,input_width=192,input_height=128,parameters=sum(x.numel() for x in model.parameters()),training_cases=len(train),validation_cases=len(val))
    (out/'config.json').write_text(json.dumps(meta,indent=2))
    best=(-1.,-float('inf'));stale=0;history=[]
    print(meta,flush=True)
    for epoch in range(1,a.epochs+1):
        model.train();total=0.;n=0
        for i,(x,y) in enumerate(dl,1):
            opt.zero_grad();l=loss(model(x),y,enhanced)
            if not torch.isfinite(l): raise ValueError('Nonfinite loss')
            l.backward();opt.step();total+=l.item()*len(x);n+=len(x)
            if i%25==0 or i==len(dl): print(f'Epoch {epoch} batch {i}/{len(dl)} loss={l.item():.4f}',flush=True)
        model.eval();scores=[];errors=[];failed=0
        for row in val.to_dict('records'):
            image,ref,_,scale,hc=reference(row);pred=predict(model,image,preserve)
            scores.append(2*np.count_nonzero(pred & ref)/(int(pred.sum())+int(ref.sum())))
            e=largest_ellipse(pred)
            if e is None or min(e[1])<=0: failed+=1
            else:
                v=calculate_perimeter(e,scale)
                if not np.isfinite(v): failed+=1
                else: errors.append(abs(v-hc))
        dice=float(np.mean(scores));mae=float(np.mean(errors)) if errors else None
        rec=dict(epoch=epoch,train_loss=total/n,val_dice=dice,val_hc_mae_mm=mae,failed=failed)
        history.append(rec);pd.DataFrame(history).to_csv(out/'training_history.csv',index=False);print(rec,flush=True)
        # Select by all-case Dice; MAE tie-breaker only when all measurements succeed.
        key=(dice,-mae if mae is not None and failed==0 else -float('inf'))
        if key>best:
            best=key;stale=0;torch.save({**meta,'epoch':epoch,'validation_dice':dice,'model_state_dict':model.state_dict()},out/'best_csm.pt')
        else: stale+=1
        if stale>=a.patience: break
    print('Saved:',out/'best_csm.pt',flush=True)
if __name__=='__main__':main()
