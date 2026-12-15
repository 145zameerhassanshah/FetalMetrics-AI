"""Integration tests in a temporary database, never the user's database."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

class ReleaseTests(unittest.TestCase):
    def test_migrations_and_api_workflow(self):
        with tempfile.TemporaryDirectory() as folder:
            env={**os.environ,'FETALMETRICS_DB_PATH':str(Path(folder)/'test.db'),'FM_RESEARCH_MODE':'false','FM_SECURE_COOKIE':'0'}
            migration=subprocess.run([sys.executable,'-m','alembic','-c','alembic.enterprise.ini','upgrade','head'],cwd=ROOT,env=env,capture_output=True,text=True,timeout=300)
            self.assertEqual(migration.returncode,0,migration.stdout+migration.stderr)
            test=subprocess.run([sys.executable,str(ROOT/'backend/tests/integration_workflow.py')],cwd=ROOT,env={**env,'PYTHONPATH':str(ROOT)},capture_output=True,text=True,timeout=300)
            self.assertEqual(test.returncode,0,test.stdout+test.stderr)

    def test_account_setup_and_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            env={**os.environ,'FETALMETRICS_DB_PATH':str(Path(folder)/'test.db'),'FM_RESEARCH_MODE':'false','FM_SECURE_COOKIE':'0'}
            migration=subprocess.run([sys.executable,'-m','alembic','-c','alembic.enterprise.ini','upgrade','head'],cwd=ROOT,env=env,capture_output=True,text=True,timeout=300)
            self.assertEqual(migration.returncode,0,migration.stdout+migration.stderr)
            test=subprocess.run([sys.executable,str(ROOT/'backend/tests/account_workflow.py')],cwd=ROOT,env={**env,'PYTHONPATH':str(ROOT)},capture_output=True,text=True,timeout=300)
            self.assertEqual(test.returncode,0,test.stdout+test.stderr)

if __name__=='__main__':unittest.main()
