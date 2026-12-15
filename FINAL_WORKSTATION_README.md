# Submission workstation update
Merge this patch into the existing project after training stops and servers are closed. Back up source and database first. No migration or dependency installation is needed. Existing checkpoints and data are not included or overwritten.

## Freeze, calibrate, and run
Use the final evaluated checkpoint, selected using validation only. Example for CSM Base:

```powershell
python -m scripts.calibrate_csm --checkpoint outputs/csm_base/best_csm.pt --confirm-frozen
$env:FM_MODEL="CSM-BASE"
$env:FM_CPU_THREADS="1"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
If enhanced wins on the validation comparison, substitute `outputs/csm_enhanced/best_csm.pt` and `CSM-ENHANCED`. Calibration does not train weights; it evaluates 70 calibration cases, groups by recorded subject, and computes a conservative group-maximum absolute error reference among groups with successful measurements. Insufficient groups fail closed. Reference band excludes known development/calibration images, requires exact HC18 image hash and scale, and is not a patient-specific uncertainty estimate. The independent holdout remains for final validation; do not tune on it. Existing scans must be reanalysed to store new metadata; preserve reviewed records and use a new test examination where appropriate.

In a second terminal run `cd frontend` then `npm run dev`. Use a clinician account for review and finalized versions. Technical flags are heuristics, not validated anatomical classification. Print/Save PDF is the browser print workflow. Saved report versions preserve measurement metadata, not immutable scan image bytes. DICOM, clinical growth centiles, complete anatomical suitability detection and clinical validation remain out of scope for this patch. Test with de-identified research images only.

Tests: 4 new unit tests passed; 5 frontend syntax transpilation checks passed. Full test suite was started but the integration workflow did not finish within the tool timeout. Full production build and browser workflow were not tested here. No clinical accuracy or coverage is claimed.
