# FetalMetrics AI — audited HC workstation source

This is a consolidated source update based on the supplied installed source archive. It is not a medical device certification or a clinically validated diagnostic system. Its scope is fetal head circumference measurement assistance, not all fetal biometric or anatomical measurements.

## Install
1. Finish or stop training and stop the frontend/backend servers before merging. Back up your project and database first.
2. Extract this ZIP into the existing FetalMetrics-AI root, replacing source files. Do not delete `.venv`, `frontend/node_modules`, `data`, `outputs`, external source or environment configuration. Existing DB migrations are unchanged. No new dependency required.
3. From project root in activated PowerShell:

```powershell
$env:FM_MODEL="CSM-BASE"
$env:FM_CPU_THREADS="1"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal check `Invoke-RestMethod http://127.0.0.1:8000/health`. It must identify CSM-BASE, epoch 5 and hash `63b3ae3ac1601330bdeece2f4d88d7a813887b2ffa10563e5cfe4b3326bf9479` for the reported baseline. If the checkpoint changes, do not reuse an unrelated calibration file.

In another terminal:

```powershell
cd frontend
npm run dev
```

Use a clinician account for verification and report saving. Existing completed scans retain their original model/measurement. For a fresh CSM demonstration, upload an original supported HC18 scan into a new examination. Do not rename an arbitrary image to a dataset filename; original bytes are verified.

## Measurement workflow
- Original PNG/JPEG scan: automatic HC if the verified HC18 scale is available. Other images require confirmed physical calibration, not inferred millimetres.
- For an image with a known ultrasound device ruler and verified isotropic geometry, a clinician can select two ruler marks and confirm their physical separation. The server records provenance and computes the scale. If geometry or distance is uncertain, do not use this path; obtain a calibrated export or a device measurement. No arbitrary pixel size entry. The ruler feature is not clinically validated.
- Inspect the outline and repeat prediction difference. A horizontal reflection check measures consistency, not absolute error. No confidence percentage is fabricated.
- A model-matched calibration band is shown only for eligible unseen HC18 originals with reference scale. It is a group-level successful-case research reference, not individual error. Training, validation and calibration images are excluded. External images do not inherit it.
- An accepted AI value is distinguished from an independently measured value. A difference is calculated only for a separately recorded independent HC. The user can reject the measurement. Report versions preserve recorded decisions; original scan is included. Clinical approval is distinct from model accuracy.

## Research model selection
CSM Base is the default here because the supplied logs report completed evaluation and calibration. Enhanced training was still in progress. Compare the final saved enhanced checkpoint on validation before selecting it, and calibrate only the frozen chosen model. Do not choose solely by Dice. Avoid further selection using holdout results. No 97%+ or international clinical validation claim.

## Verification performed for this update
- 20 focused Python unit/synthetic inference tests passed (CSM runtime, training, geometry, calibration, stability, ruler and metrics).
- 86 frontend TS/TSX source files passed TypeScript transpilation/syntax diagnostics. This is not a full typecheck, browser test or production build.
- Python compileall passed. Isolated account setup/recovery integration test passed. The full API workflow suite timed out before a final result; restore test not confirmed in this run.
- Local dataset, weights, user database and node_modules were not provided. Real checkpoint startup and clinician workflow must be verified locally. DICOM/cine, arbitrary image scale detection, independently validated patient-specific uncertainty, external clinical validation and certification remain outside this release.
