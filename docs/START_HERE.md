# FetalMetrics AI — integrated research/demo release

## Read before copying

This is a source-only correction of the supplied project snapshot. It is not an installer and contains no live patient database, images, credentials, model checkpoint, virtual environment, or Node dependencies. The source archive contains the exported files plus changes; it is not a standalone clinical product. Preserve your existing `data`, `outputs`, `.venv`, `.env*`, `node_modules` and any files omitted by your original export. Use the corrected-files archive to update the matching paths only. Back up your source and data first. Do not delete an existing folder and replace it with the exported folder.

The corrected `c03f512bd643` and `a81f290bc421` migrations repair the fresh-install path. They do not rerun on an existing database already stamped with those revisions. The new `d14a623ce754` revision creates append-only reviews. The supplied local audit indicated the review table is absent; if your local state has changed, inspect `alembic current` before applying. Never stamp a revision merely to suppress an error.

## Existing Windows installation

1. Stop all backend and frontend processes. Keep a separate copy of the source and local configuration. Extract the corrected-files ZIP to a separate folder. Manually copy files to the same relative paths under your existing `FetalMetrics-AI` project root; confirm overwrites. Do not extract over the data directory.
2. From the project root with the existing venv activated:

```powershell
python -m scripts.backup_database --confirm-offline
alembic -c alembic.enterprise.ini current
alembic -c alembic.enterprise.ini upgrade head
alembic -c alembic.enterprise.ini current
python -m unittest discover -s backend/tests -v
python -m scripts.release_check
```

The expected head is `d14a623ce754`. The backup includes the database and known storage directories plus B1 checkpoint if present. Keep it private, on encrypted storage; it is not encrypted by this script. It does not include raw HC18 data or environment/configuration files. Restore-test in an isolated copy before any live recovery; legacy absolute paths may need relocation. Preserve any storage not located in the documented directories.

3. Start backend from root in a separate PowerShell terminal:

```powershell
$env:FM_RESEARCH_MODE = "false"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

4. In frontend `.env.local`, preserve existing variables and set `NEXT_PUBLIC_RESEARCH_MODE=false`. From another terminal:

```powershell
cd frontend
npx tsc --noEmit
npm run build
npm run start
```

Use `npm run dev` instead of `npm run start` for development. Do not run both on the same port. Open http://localhost:3000. The existing B1 checkpoint must be at `outputs/unet_b1/best_unet.pt`; the HC18 originals and CSVs must remain in their current paths under `data/raw`. Do not replace the trained checkpoint with random weights.

For authorized research access only, set `FM_RESEARCH_MODE=true` before starting backend and `NEXT_PUBLIC_RESEARCH_MODE=true` before building/restarting frontend. The existing backend requires a single organization for legacy research records because they lack organization ownership. Previous Scans is under AI Research. Do not migrate unlinked scans to patients without verified identity.

Fresh installations additionally need compatible Python/Node dependencies (the original lock files are included, but the Python requirements lock is not proven complete for the enterprise stack), a trusted trained checkpoint and authorized reference dataset, `alembic upgrade head`, and `python scripts/create_admin.py` once. Never run create_admin against an existing organization. Use staff management to create clinician and researcher accounts; self-registration is intentionally not enabled. Administrator accounts cannot be deactivated through staff management.

## User acceptance walkthrough (de-identified test data only)

- Sign in as administrator; check dashboard numbers, existing profile and patient records. Create a clinician from Staff Management; sign in as clinician. Use unique test credentials. Change the initial password through My Profile.
- Register a synthetic patient, add pregnancy and baby records, then New Ultrasound. Upload an unchanged HC18 reference PNG to exercise the actual trained model. Check original and overlay. Upload a separate non-HC18 PNG and verify it is stored without inventing a physical scale or HC result. Try invalid formats and duplicate uploads.
- Open Patient Profile → Scan History → View Scan; compare only the same baby's measurement history. Save an independent clinician review with method and notes. Review decisions do not overwrite original AI values. Comparison currently remains AI-only, not a verified growth assessment.
- Open Reports, wait for review information to load, then Print / Save PDF. Verify print preview, long filenames, multiple pages, archived records, and keyboard accessibility.
- Check admin/clinician/researcher permissions, disabled accounts, research mode, login/logout, and mobile layout. Verify previous six study records/four analyses are still available in the authorized legacy workspace (counts refer to the user's original audit, not this synthetic test database).

## Verification performed in preparation

- Fresh isolated SQLite migration chain passed.
- Five unittest tests passed: circle perimeter, empty mask, synthetic ellipse fitting, invalid number rejection, and isolated API workflow (including login, CSRF, patient/pregnancy, scan creation, image storage, unknown-scale refusal, review, staff provisioning/deactivation, role restrictions, organization isolation).
- Python compileall passed; 53 frontend source TypeScript/TSX files passed syntax transpilation. This is not a dependency-aware typecheck or browser test.
- The source does not contain the original trained checkpoint, data or node_modules. Trained inference, full production build, real browser E2E, performance/load testing, existing database migration and restore testing are not verified here. `smoke_refactor.py` is an older standalone smoke script; use the new unittest suite instead.

## Release boundary

Not clinically validated, not for diagnosis, de-identified test data only. The existing automatic calibration only matches byte-identical HC18 images; arbitrary clinical images and DICOM are not supported. Model accuracy, independent validation, device compatibility, privacy/security assessment, user provisioning controls, encrypted storage/backup, recovery drills and applicable medical-device requirements remain necessary before clinical/commercial deployment. No new trained models or fake confidence/accuracy values have been added. The original B0/B1 research sources and checkpoints on your local disk are preserved.
