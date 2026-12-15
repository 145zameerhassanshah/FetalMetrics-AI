"""Local release checks; no claim of clinical validation."""
import compileall,json,os,sqlite3,subprocess,sys,shutil
from contextlib import closing
from pathlib import Path
from datetime import datetime,timezone
from backend.config.database import database_config
ROOT=Path(__file__).resolve().parents[1]
results=[]
def record(name,passed,detail=''):
    results.append({'test':name,'passed':bool(passed),'details':detail});print(f"[{'PASS' if passed else 'FAIL'}] {name}",flush=True)
    if detail:print(detail,flush=True)
def run(name,args,cwd=ROOT):
    try:
        p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=1200)
        output=(p.stdout+'\n'+p.stderr).strip();record(name,p.returncode==0 and 'Ran 0 tests' not in output,output[-5000:])
    except Exception as e:record(name,False,str(e))
def db_checks():
    path=Path(database_config.DATABASE_PATH).resolve()
    if not path.is_file():record('Database availability',False);return
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as c:
        record('SQLite integrity',c.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
        record('Foreign keys',not c.execute('PRAGMA foreign_key_check').fetchall())
        required=set('users organizations user_sessions audit_logs patients pregnancies fetuses studies study_analyses examination_links examination_images examination_reviews examination_reports password_recovery_tokens access_roles access_policy access_assignments activity_receipts'.split());tables={x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")};record('Required tables',required<=tables,', '.join(sorted(required-tables)))
        if required<=tables:
            record('Measurement integrity',c.execute("SELECT COUNT(*) FROM examination_images WHERE hc_mm IS NOT NULL AND (hc_mm<=0 OR pixel_size_mm IS NULL OR pixel_size_mm<=0 OR analysis_status<>'completed')").fetchone()[0]==0)
            previous=c.execute('SELECT COUNT(*) FROM studies WHERE NOT EXISTS(SELECT 1 FROM examination_links WHERE study_id=studies.id)').fetchone()[0];analyses=c.execute('SELECT COUNT(*) FROM study_analyses').fetchone()[0]
            print(f'Legacy records (informational): {previous} studies; {analyses} analyses')
            record('Legacy and patient-linked isolation',c.execute('SELECT COUNT(*) FROM study_analyses JOIN examination_links ON study_analyses.study_id=examination_links.study_id').fetchone()[0]==0)
def main():
    record('Python syntax',compileall.compile_dir(str(ROOT/'backend'),quiet=1))
    try:db_checks()
    except Exception as e:record('Database checks',False,str(e))
    run('Alembic head check',[sys.executable,'-m','alembic','-c','alembic.enterprise.ini','current','--check-heads'])
    run('Backend unit and integration tests',[sys.executable,'-m','unittest','discover','-s','backend/tests','-v'])
    try:
        from backend.main import app
        from backend.core.api_contracts import missing_routes
        missing=missing_routes(app)
        record('API contracts',not missing,'\n'.join(missing))
    except Exception as e:record('API contracts',False,str(e))
    node=shutil.which('node');front=ROOT/'frontend'
    for name,script,args in [('Frontend TypeScript','typescript/bin/tsc',['--noEmit']),('Production build','next/dist/bin/next',['build'])]:
        entry=front/'node_modules'/script
        if node and entry.is_file():run(name,[node,str(entry),*args],front)
        else:record(name,False,'Frontend dependencies not installed.')
    out=ROOT/'outputs'/'release_check.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'generated_at':datetime.now(timezone.utc).isoformat(),'results':results,'clinical_validation':False},indent=2),encoding='utf-8')
    passed=sum(r['passed'] for r in results);print(f'CHECKS PASSED: {passed}/{len(results)}. Report: {out}\nBrowser acceptance and trained-model validation remain separate.')
    return int(passed!=len(results))
if __name__=='__main__':sys.exit(main())
