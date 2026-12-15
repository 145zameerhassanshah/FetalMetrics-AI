# FetalMetrics AI — Integrated workspace upgrade

This archive combines the consolidated source, product-entry upgrade, and new workspace modules in one merge-ready package. It is an academic prototype, not a clinically validated medical product. It contains no patient data, model weights, or dataset downloads.

## Install on the existing Windows project

1. Stop both frontend and backend. Keep the already verified private backup and make a copy of the current source files if storage allows.
2. Extract this ZIP **into the existing FetalMetrics-AI root** (the directory containing `backend`, `frontend`, `scripts`, `alembic.enterprise.ini`). Merge/replace source files. Do not delete `.venv`, `data`, `outputs`, `.env`, or `frontend/node_modules`. Do not create a nested FetalMetrics-AI directory.
3. Activate the existing virtual environment. Run these commands separately, not the terminal output:

```powershell
python -m alembic -c alembic.enterprise.ini upgrade head
python -m scripts.release_check
```

Expected migration head: `ab92f134c801`. The migration chain includes both account recovery and workspace access. If any check fails, stop and keep the output; do not stamp or downgrade the live database. The ZIP has no dependencies to reinstall. With critically low C: free space, use the existing D: temporary directory and resolve Windows free-space pressure before building.

Backend (project root):

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Frontend (separate terminal, frontend directory):

```powershell
npm run dev
```

Visit http://localhost:3000/ for the public landing page. Existing accounts and original passwords remain valid. First-workspace registration is intentionally available only for an empty, operator-authorized installation. Password recovery uses one-time local administrator-issued codes, not a simulated email service.

## What's included and how to demonstrate it

- Public landing, sign-in, initial workspace setup, local password recovery, profile and session security.
- Existing patient/pregnancy/fetus/examination workflow, actual B1 inference, original/overlay/side-by-side viewer, full-screen individual image viewer, zoom, brightness, contrast, previous-measurement comparison, independent review, and versioned printable reports.
- Custom role profiles with multiple assignments for non-administrators. Existing administrator privileges are protected. Existing staff keep default access until a custom policy is applied. Clinical reading is deliberately a single shared permission because patient, examination, review and report records expose related information. Separate write permissions restrict patient changes, scan operations, review submission and report finalization. Custom roles cannot expand a base professional role. Empty assignments revoke all clinical/research access. Server rejects disallowed requests; navigation, dashboard visibility, new scan controls and review/report controls use effective permissions. Some older forms still expose controls that may be denied by the API.
- Persistent personal activity notifications (actual audit events and directed access changes), unread count, mark-one/all read. Polling is every 15 seconds for the bell; background polling does not renew idle sessions. No WebSocket, scheduled alerts, or clinician routing yet.
- User management, role management, separate activity history, existing audit data and backup archive history. Offline backup and isolated verified recovery (see below). No live overwrite, automated backups or encryption service.
- Workspace assistant uses current authorized workload counts and built-in workflow guidance via deterministic topic buttons; no free-text medical NLP model, external API or diagnosis generation.
- Workspace light/dark/system theme and English/Urdu/Roman Urdu navigation labels, saved in the current browser. Full clinical-form/report translation and complete visual/browser accessibility validation remain pending.
- B2 size-balanced training script and checkpoint-selectable evaluator. B1 remains the running model until a separately validated replacement is deliberately integrated.

Use de-identified HC18 reference images for an actual calibrated B1 inference. Do not fabricate patient records, clinical diagnoses, reviewer credentials or measured values. If a scale is unavailable, the system must not invent a millimeter result. Retain the actual validation limitation on reports and help.

## Offline backup recovery

Stop backend before creating a backup. Backups are private and unencrypted. To verify and recover into a NEW directory outside the live project (never overwrite live files):

```powershell
python -m scripts.verify_restore "D:\path\to\actual-backup.zip" "D:\FetalMetrics_Restore_Test"
```

The script validates archive membership, sizes, SHA-256 checksums and SQLite integrity/foreign keys. It rejects an existing destination. Legacy absolute image paths may need relocation. This does not switch the live database to the recovered copy.

## Research experiments (optional after submission-critical application checks)

The new B2 script is a controlled size-balanced sampler experiment on the existing 587 deduplicated training and 79 validation cases. It preserves B1, reads the verified original manifest, uses the same SmallUNet and BCE+Dice objective, and writes to a new `outputs/unet_b2` directory. It refuses to overwrite an existing B2 output directory. CPU training is not required to install the software; it may be slow on the user's 2-core laptop.

```powershell
python -m scripts.train_b2
python -m scripts.evaluate_checkpoint --split validation --checkpoint outputs/unet_b2/best_unet.pt
```

Do not use the reserved holdout for tuning. B2 has not been trained or evaluated in this package. No improvement is claimed. Multicentre 2026 data/checkpoints are not included or integrated. The candidate dataset requires an actual annotation/license/overlap audit before use; no need to download the full archive before the submission if disk space is insufficient.

## Verification in the build environment

- Python compile checks and API contract preflight passed.
- Alembic migration head verified.
- 11/11 backend tests passed on isolated temporary databases, including existing patient/exam/review/report workflow, account lifecycle, custom role restrictions/revocation, organization isolation, notification receipts, assistant requests, and backup checksum/restore test.
- All 82 frontend TS/TSX files passed syntax transpilation. CSS parsed with PostCSS.
- Full frontend typecheck, production build and browser acceptance **not executed for this release**, because the exact Next.js dependencies are not installed in the build environment. Run `scripts.release_check` on the existing laptop with its installed dependencies.
- Actual checkpoint and data not available in the build environment; no new trained-model inference or clinical validation run here.

## Remaining scope

Multi-anatomy automated BPD/OFD/AC/FL, independent datasets, a calibrated reliability model, DICOM/cine import, manual calipers/ellipse annotations, growth/EFW, complete appointment/department lifecycle, complete per-module read permissions, resource-level staff assignment, complete multilingual forms, free-text contextual AI assistant, automatic backup, live restore orchestration and complete video demonstration remain unfinished. The new package is an integrated implementation increment, not the final clinical-grade product.
