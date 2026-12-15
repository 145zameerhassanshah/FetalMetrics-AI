"""List locally created offline archives without exposing their contents."""
from fastapi import APIRouter,Depends,HTTPException
from backend.database.sqlite import database
from backend.config.app import ROOT_DIR
from backend.modules.staff.access import administrator
router=APIRouter(prefix='/api/v1/backups',tags=['Backups'])
@router.get('')
def list_backups(user=Depends(administrator)):
    with database() as con:
        if con.execute('SELECT COUNT(*) FROM organizations').fetchone()[0]!=1:raise HTTPException(403,'System backups are managed by the local system operator.')
    path=ROOT_DIR/'data'/'backups'
    rows=[]
    if path.is_dir():
        for file in sorted(path.glob('fetalmetrics_*.zip'),reverse=True):
            if not file.is_file() or file.is_symlink():continue
            stat=file.stat();rows.append({'name':file.name,'bytes':stat.st_size,'modified_at':int(stat.st_mtime)})
    return {'items':rows}
