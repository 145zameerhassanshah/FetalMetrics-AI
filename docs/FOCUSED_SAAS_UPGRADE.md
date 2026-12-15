# FetalMetrics AI — Focused SaaS UX upgrade

Install over the previously installed Corrected Files release (d14a623ce754). Includes the earlier Workflow Upgrade files so that package need not be installed separately. Expected Alembic head: e25b734df865.

## Install (Windows PowerShell)
1. Stop backend and frontend. In the existing project root, run `python -m scripts.backup_database --confirm-offline` and confirm success. Keep the verified backup private.
2. Extract this ZIP into a temporary directory. Copy the contents (backend, frontend, scripts, docs) into the existing FetalMetrics-AI project root, after backing up the affected source files. Merge and replace only the provided files. Do not replace or delete `.venv`, `data`, `outputs`, environment files, or `frontend/node_modules`.
3. Run `alembic -c alembic.enterprise.ini upgrade head`, then `alembic -c alembic.enterprise.ini current`. Expected revision: e25b734df865 (head). No additional schema migration is introduced by this UX batch.
4. Run `python -m unittest discover -s backend/tests -v`, then `python -m scripts.release_check`. If any failure appears, stop and inspect the output. The release check includes full TypeScript and production build when dependencies are present.
5. Start backend from project root: `$env:FM_RESEARCH_MODE = "false"`; `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`. In a separate terminal `cd frontend; npm run dev`; set `NEXT_PUBLIC_RESEARCH_MODE=false` in existing .env.local for the operational preview. Open http://localhost:3000.

## Acceptance checklist (use de-identified test data only)
- Administrator: verify Settings is visible, staff can be managed, audit activity shows only current organization, direct research routes remain restricted when disabled.
- Clinician: open patient, pregnancy and baby, create scan, upload image, inspect original/overlay if available; image switch, zoom, brightness and contrast; verify measurement scale unavailable when no trusted scale is present; record independent decision; verify saved status and history; view report directly from scan and save reviewed report version. Confirm review decision changes update the draft; prior versions remain snapshots.
- Administrator cannot record clinical review or finalize reviewed version. Researcher cannot enter operational routes or admin settings. Test using separate authorized test accounts.
- Confirm four dashboard counts match records: registered patients; examinations dated today (server local date); images awaiting decision; active scans with at least one saved report version. Saved version count does not imply current approval or clinical readiness.
- Validate 1440px, 1280px and mobile layout, print draft and saved version separately, check errors/loading states. Run on actual local dependencies.

## Scope and evidence
This is a research/demo UI enhancement, not a clinically validated or hosted SaaS product. Existing backend model and data remain unchanged. Existing fixed roles admin, clinician, researcher retained; a distinct operator role is not implemented. Settings organization details are read-only and backup actions remain offline CLI. Current review queue is unassigned organization-wide; no clinician credential verification or assignment. Interactive manual ellipse editor, DICOM, validated clinical image quality/scale/uncertainty, and broader clinical validation remain outstanding. The supplied source was checked with Python compilation, five backend tests (including fresh migrations and API workflow), and syntax-only TypeScript transpilation of 57 files. Full dependency-aware frontend build, browser testing, actual model inference and clinical validation were not performed in the packaging environment. No live database, patient data, model weights or credentials included.
