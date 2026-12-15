"""Read-only source and API preflight; does not start the AI or migrate data."""
import sys
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from backend.config.app import ROOT_DIR
from backend.core.api_contracts import missing_routes

REQUIRED_FILES = (
    'backend/modules/ultrasounds/workflow_router.py',
    'backend/database/migrations/versions/e25b734df865_report_versions.py',
    'backend/modules/patients/crud/create.py',
    'backend/modules/pregnancies/crud/create.py',
    'backend/modules/staff/crud/create.py',
    'frontend/src/app/dashboard/reviews/page.tsx',
    'frontend/src/app/dashboard/settings/page.tsx',
)

def main():
    missing = [name for name in REQUIRED_FILES if not (ROOT_DIR / name).is_file()]
    if missing:
        print('Missing source files:', *missing, sep='\n')
        return 1
    from backend.main import app
    missing = missing_routes(app)
    if missing:
        print('Missing registered API routes:', *missing, sep='\n')
        return 1
    print('PASS: required files and API contracts')
    for package in ('fastapi', 'starlette', 'sqlalchemy', 'alembic', 'torch', 'httpx', 'httpx2'):
        try:
            print(f'{package}: {version(package)}')
        except PackageNotFoundError:
            print(f'{package}: not installed')
    from backend.ai.config import CHECKPOINT
    print('B1 checkpoint:', 'present' if CHECKPOINT.is_file() else 'missing (model check required)')
    return 0

if __name__ == '__main__':
    sys.exit(main())
