"""Verify an offline FetalMetrics archive and extract only into a new isolated directory."""
import argparse,hashlib,json,shutil,sqlite3,zipfile
from pathlib import Path,PurePosixPath
from contextlib import closing
from backend.config.app import ROOT_DIR

def restore(archive, destination):
    destination=destination.resolve()
    if destination.exists() or ROOT_DIR.resolve() in destination.parents or destination in ROOT_DIR.resolve().parents or destination==ROOT_DIR.resolve():
        raise ValueError('Use a new directory outside the live project.')
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('backup_manifest.json'))
        files=manifest['files'];names=[f['path'] for f in files]
        if len(names)!=len(set(names)) or len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(names)|{'backup_manifest.json'}:raise ValueError('Archive contents do not match manifest.')
        if 'data/app/fetalmetrics.db' not in names:raise ValueError('Database missing from archive.')
        for f in files:
            name=f['path'];p=PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or not name or z.getinfo(name).file_size!=f['bytes']:raise ValueError('Unsafe archive or size mismatch.')
        destination.mkdir(parents=True,exist_ok=False)
        try:
            for f in files:
                target=destination.joinpath(*PurePosixPath(f['path']).parts);target.parent.mkdir(parents=True,exist_ok=True);digest=hashlib.sha256()
                with z.open(f['path']) as source,target.open('xb') as out:
                    while block:=source.read(1024*1024):digest.update(block);out.write(block)
                if digest.hexdigest()!=f['sha256']:raise ValueError('Checksum mismatch: '+f['path'])
            with closing(sqlite3.connect(str(destination/'data/app/fetalmetrics.db'))) as con:
                if con.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or con.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Restored database integrity failed.')
            (destination/'backup_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        except Exception:
            shutil.rmtree(destination);raise
    return len(files)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();count=restore(a.archive,a.destination);print(f'PASS: {count} files verified and restored in isolated directory: {a.destination}. Live database unchanged.')
if __name__=='__main__':main()
