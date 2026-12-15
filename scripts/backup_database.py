"""Offline application data backup. Keep output private; archive is not encrypted."""
import argparse
import hashlib
import json
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from backend.config.app import ROOT_DIR
from backend.config.database import database_config
from backend.ai.config import CHECKPOINT

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-offline',action='store_true',help='Confirm all backend workers are stopped before copying files')
    args=parser.parse_args()
    if not args.confirm_offline:parser.error('Stop the backend and pass --confirm-offline.')
    db=Path(database_config.DATABASE_PATH).resolve()
    if not db.is_file():raise FileNotFoundError(db)
    target=ROOT_DIR/'data'/'backups';target.mkdir(parents=True,exist_ok=True)
    output=target/f"fetalmetrics_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}.zip"
    staging=output.with_suffix('.partial');manifest=[]
    with tempfile.TemporaryDirectory() as folder:
        copy=Path(folder)/'fetalmetrics.db'
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(copy)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or dst.execute('PRAGMA foreign_key_check').fetchall():raise RuntimeError('Database backup verification failed')
        try:
            with zipfile.ZipFile(staging,'w',zipfile.ZIP_DEFLATED) as archive:
                def add(path,relative):
                    if path.is_symlink():raise RuntimeError('Unexpected symbolic link in storage')
                    archive.write(path,relative);digest=hashlib.sha256()
                    with path.open('rb') as f:
                        for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
                    manifest.append({'path':relative,'sha256':digest.hexdigest(),'bytes':path.stat().st_size})
                add(copy,'data/app/fetalmetrics.db')
                for name in ('study_storage','examination_storage','profile_photos'):
                    directory=ROOT_DIR/'data'/name
                    if directory.is_dir():
                        for p in sorted(directory.rglob('*')):
                            if p.is_file():add(p,p.relative_to(ROOT_DIR).as_posix())
                if CHECKPOINT.is_file():add(CHECKPOINT,CHECKPOINT.relative_to(ROOT_DIR).as_posix())
                archive.writestr('backup_manifest.json',json.dumps({'created_at':datetime.now(timezone.utc).isoformat(),'files':manifest,'checkpoint_included':CHECKPOINT.is_file()},indent=2))
            with zipfile.ZipFile(staging) as archive:
                if archive.testzip():raise RuntimeError('Backup ZIP verification failed')
            staging.rename(output)
        finally:staging.unlink(missing_ok=True)
    print('Backup verified:',output,'\nKeep private. Restore into an isolated copy first; legacy absolute image paths may need relocation.')
if __name__=='__main__':main()
