# FetalMetrics AI — targeted workflow and report patch

Apply to the exact source ZIP supplied on 15 December 2026. Stop the frontend and backend first. Extract this archive outside the project, then run Apply-Patch.ps1 from your project root as described below. The script backs up replaced files and refuses to overwrite unexpectedly changed originals. No database, model weights, datasets, dependencies, or environment files are included or changed.

## Changes
- One local isolated A4 print document for draft, saved and legacy research reports. Removes conflicting report-specific visibility CSS, waits for authenticated images, displays an error if images cannot load, and excludes interactive controls. Browser print preview must still be checked; this is not a tested browser PDF renderer.
- Draft report includes exact pixel scale and model name. New saved report snapshots preserve pixel scale; old snapshots retain unavailable values rather than reading current scale. Existing saved snapshots are unchanged. Saved reports still reference original image storage; immutable image retention is not verified.
- Distinguishes screening-withheld from technical analysis failure. Labels successful AI measurements as experimental. Review link is role-aware; report finalization checks clinician role and permission on both frontend and backend.
- Adds the missing Backup & Restore navigation page with existing offline commands, without implementing unsafe live restoration or claiming the backup includes all dual-model files.

## Apply (Windows PowerShell, project root)
`powershell -ExecutionPolicy Bypass -File "D:\path\to\extracted\Apply-Patch.ps1"`

## Verification on your computer
1. Stop existing services; apply patch. In frontend run `npx tsc --noEmit` and `npm run build` (separately from backend to conserve RAM).
2. Start backend with FM_MODEL=CSM-DUAL, then frontend. Test 000_HC.png: 304.9 mm; 008_HC.png: withheld. Test unknown image: scale unavailable.
3. Draft and saved report: print to A4 PDF with browser headers/footers off, ensure original and overlay where available, patient/scan identifiers, HC, scale, disclaimer, and no dashboard or blank pages. Test multi-image, failed image, dark theme, cancel and retry. Save reviewed versions using authorized clinician account only; use dummy patient data.
4. Refresh, restart, confirm persistence, review history and audit. Backup page must open and show offline instructions. Run `python -m scripts.release_check` with local dependencies and data installed (review script before executing on live data).

## Scope and blockers
Source inventory and syntax checks cover 204 Python files and 85 original TS/TSX files, but semantic review is targeted, not an exhaustive security or workflow audit. Node dependencies, model weights and patient DB were excluded from upload; full TypeScript type check, production build, authenticated browser printing, backend integration, backup/restore, and external clinical validation are not verified here. No changes to frozen model or policy. Known limitations: 3/10 synthetic invalid inputs accepted; reference-only automatic calibration; no independent hospital accuracy. Research-only; no diagnosis or autonomous clinical use.
