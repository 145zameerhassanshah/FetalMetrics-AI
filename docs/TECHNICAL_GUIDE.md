# FetalMetrics AI — consolidated engineering and AI guide

## 1. Installation and version consistency
This source consolidates the integrated release, workflow/SaaS upgrade and modular patient/pregnancy/staff refactor. It also adds API route diagnostics and model evaluation utilities. No database, image, checkpoint, environment secret or node_modules is included. Do not replace or remove those directories. Back up locally modified source before overlaying this package. Stop both servers first. Run the existing `python -m scripts.backup_database --confirm-offline` against your actual application data before migration. The expected Alembic head is `e25b734df865`. Do not stamp the database to bypass migration errors.

From the project root with the existing virtual environment activated:

```powershell
python -m scripts.check_installation
python -m alembic -c alembic.enterprise.ini upgrade head
python -m alembic -c alembic.enterprise.ini current
python -m pip check
python -m unittest discover -s backend/tests -v
python -m scripts.release_check
python -m scripts.check_model
```

The source check imports the API without loading the model or migrating data. The integration suite creates a temporary database; its synthetic fixtures never enter the application database. If the local queue fails, the improved test prints the URL, status and response. A 404 suggests an unregistered/missing router; a 401/403 suggests authentication or authorization; an unexpected 200 response indicates a contract mismatch. Do not change the expected `total` field or bypass the test. The exact original failure was not reproduced against the merged source.

## 2. Technology choices
| Layer | Technology | Reason |
|---|---|---|
| Frontend | Next.js App Router, React, TypeScript | Route composition, reusable components, typed API integration |
| Styling | CSS (single globals.css), Lucide icons | Consistency without a separate UI framework |
| Feedback | Sonner | Accessible operational toast feedback |
| API | Python, FastAPI, Pydantic | Typed REST endpoints, validation, OpenAPI |
| Server | Uvicorn | Local ASGI application server |
| Data | SQLite, SQLAlchemy 2, sqlite3 | Local persistent storage; existing repository and transaction patterns |
| Schema | Alembic | Forward migrations with version history |
| Authentication | scrypt hashes, opaque hashed session tokens, HTTP-only cookies, origin checks | Local account and session protection |
| Imaging | Pillow, OpenCV, NumPy | Validation, grayscale decoding, resizing, masks, components, ellipses |
| Training/inference | PyTorch CPU | Trainable segmentation and local inference without external AI services |
| Dataset/evaluation | pandas, scikit-learn, SciPy, Matplotlib | Dataset manifests, group splits, surface distances and analysis |
| Tests | unittest, FastAPI TestClient | Isolated API integration and mathematical checks |

The application dependency lists are compatibility-family declarations, not a lock generated from your Windows computer. `requirements-lock.txt` is the existing historical training snapshot. Do not reinstall an already working environment solely to match another machine. Install a CPU-compatible PyTorch build for the installed Python version if missing. Keep only one OpenCV wheel family in a clean environment. Install the TestClient transport named by the installed Starlette error (your Windows setup requested `httpx2`; this test environment uses `httpx`). Capture your actual lock after tests with `python -m pip freeze > requirements-local-verified.txt`. Frontend dependencies are specified in frontend/package.json and package-lock.json; preserve node_modules and use `npm ci` only if dependency restoration is necessary. No external medical API or cloud is needed.

## 3. Source architecture and responsibilities
- `backend/main.py`: application setup and route registration, not business logic.
- `backend/config/`: database, app and security configuration.
- `backend/core/api_contracts.py`: shared required-route contract for release and installation checks.
- `backend/database/`: ORM sessions, SQLite connection helper and Alembic migrations. Both connection approaches still exist; full repository standardization has not been completed.
- `backend/modules/patients/`: patient router, schemas, repository, validation, access helpers and separate CRUD operations.
- `backend/modules/pregnancies/crud/`: create/read/update/confirm/close operations; patient router preserves existing nested API URLs.
- `backend/modules/staff/`: schemas, access, repository and separate create/read/status/audit operations.
- `backend/modules/ultrasounds/`: examination API, storage, service, repository, review router and workflow report/queue routes. Further decomposition is still possible.
- `backend/routes/auth/`, `backend/services/`, `backend/repositories/`: current authentication and session flow. Custom RBAC, organization registration, password reset and complete role management are NOT implemented by this release.
- `backend/ai/`: calibration, image validation, checkpoint loading, inference and geometry.
- `research/models/`: SmallUNet model definition, not duplicated in the runtime loader.
- `research/evaluation/`: existing validation evaluator plus new frozen-checkpoint evaluator and metric helpers.
- `frontend/src/app/`: routing and page composition; `features/`: domain logic and components; `components/`: shared layout; `services/api-client.ts`: common HTTP client; `app/globals.css`: single styling source. Large existing frontend workspaces still need decomposition.

Runtime path: browser action -> typed API -> authenticated FastAPI route -> business operation/repository -> scoped database/storage -> validated API response -> UI. Review and reporting are separate from the original AI value; the original measurement is preserved. No arbitrary hardcoded patient records or fake model confidence are added.

## 4. Existing B0/B1 model and why SmallUNet
B0 and B1 use the same SmallUNet architecture, not two different neural networks. The current checkpoint selected by the server is `outputs/unet_b1/best_unet.pt`.

SmallUNet: one grayscale channel; encoder 1→8 then 8→16 channels; bottleneck 16→32; max pooling twice; bilinear upsampling; skip concatenations (32+16 and 16+8); decoder 48→16 then 24→8; 1×1 convolution returns one logit map. DoubleConv is two 3×3 padded convolutions with ReLU. This model is small enough for CPU training/inference. U-Net skip connections retain spatial information useful for segmentation. Parameter count recorded in the B1 config: 29,617.

B1 recorded training settings: 192×192 grayscale, normalized to [0,1]; batch 4; Adam learning rate 0.001; BCE-with-logits plus soft Dice loss; seed 42; max 35 epochs; patience 8; checkpoint selected using validation Dice. Reference annotations are converted into filled ellipse masks before resizing. Threshold 0.5. No attention block or transformer is currently in this checkpoint.

Dataset: HC18. Existing split manifest: 588 train records (587 used after exact-image deduplication), 79 validation, 70 calibration, 262 held-out records. Filename-derived groups and SHA256 checks avoid the known cross-split overlap; these groups are a proxy, not independently confirmed patient identity. Original challenge test set of 335 images is distinct from the local 262-case labeled holdout. Do not use validation/holdout images for training or tune thresholds on the holdout.

Recorded B0 validation mean Dice 0.74661164; HC MAE 40.4640 mm. Recorded B1 best validation Dice 0.83899156 at epoch 33 (training summary). Previously reported B1 HC MAE 20.52 mm requires reconfirmation from the local evaluation outputs; no B1 HC metrics file was present in the supplied source. These are not clinical accuracy claims. B1's validation Dice is computed on resized masks; the new evaluator reports original-resolution Dice, so the numbers need not match exactly.

## 5. Inference and HC computation
1. Validate supported file size/type and dimensions.
2. Match original HC18 image bytes by SHA256 to the local official calibration CSV; require exactly one positive finite mm/pixel value. Filename alone is insufficient.
3. Convert to grayscale, resize to checkpoint dimensions, normalize to [0,1].
4. Run loaded PyTorch model in evaluation/inference mode; apply sigmoid and fixed 0.5 threshold.
5. Resize binary mask to original image geometry using nearest-neighbor.
6. Select largest connected foreground component, extract contour and fit ellipse.
7. Convert diameters to physical semiaxes a and b using the verified scale. Compute Ramanujan's second ellipse circumference approximation: h=((a-b)/(a+b))², HC=π(a+b)[1+3h/(10+sqrt(4-3h))].
8. Draw overlay, store outcome and original AI measurement; independent review retains separate values.

For arbitrary scans lacking verified physical calibration, the application must not create a millimeter value. DICOM import, anisotropic physical calibration, scan-plane classifier, uncertainty, quality/failure detection and clinical validation are not established by this package. A successful contour fit is not proof of suitability or diagnostic accuracy.

## 6. Actual checkpoint and dataset evaluation
Do not retrain B1 merely to fix an API route. First verify the existing checkpoint:

```powershell
python -m scripts.check_model
```

It loads actual weights with `weights_only=True`, checks tensor compatibility and finiteness, prints model size/epoch/parameter count and SHA256, and fails if weights are missing. To run actual inference, optionally select an original de-identified local HC18 image:

```powershell
$image = Get-ChildItem data\raw\training_set -Recurse -File -Filter '*HC.png' | Select-Object -First 1
if ($null -eq $image) { throw 'HC18 original not found' }
python -m scripts.check_model --image "$($image.FullName)"
```

The command uses the real calibration and inference service, does not write patient records, and fails if no HC is produced. For evaluation, preserve the original final_training_manifest.csv and checkpoint. Run validation first to check the pipeline. Only evaluate the held-out set once the model, preprocessing, threshold and geometry are frozen:

```powershell
python -m scripts.evaluate_checkpoint --split validation
python -m scripts.evaluate_checkpoint --split holdout
```

The evaluator checks expected split counts, deduplicated training membership, cross-split group/hash overlap, naming and local original image hashes. It uses the frozen B1 checkpoint and fixed threshold, and writes new timestamped `outputs/frozen_evaluation/` directories. `predictions.csv` records each case's result, `metrics.json` records actual summary and checkpoint/manifest hashes. It reports original-resolution Dice, IoU, HD95 (maximum of the two directional 95th-percentile surface distances, in mm), HC MAE, median/p95/max absolute error, signed bias and failed measurements. Empty predicted masks receive zero overlap and unavailable HD95; unsuccessful measurements are counted separately, never imputed. MAE is calculated only over successful measurements. Reference annotation contents are not independently authenticated by the old manifest; the manifest is not proof of the model's training provenance. Do not tune against these holdout results. Real dataset/checkpoint are absent from the supplied source, so this evaluation has not run here.

Existing training scripts: `verify_dataset.py`, `audit_dataset.py`, `create_dataset_split.py`, `prepare_training_split.py`, `train_unet.py`, `train_b1.py`, `evaluate_b1.py`. Training script writes to existing outputs; back up checkpoints before any new experiment. Further models such as a larger U-Net/Attention U-Net are candidates to compare on the same split and metrics, not installed trained models. Keep the trained B1 as baseline and only replace it after independent evidence. No fake model weights are supplied.

## 7. Verification scope
This consolidated package was tested against fresh isolated SQLite migrations and a 9-test unittest suite: four geometry tests, four overlap/surface-distance metric tests, one combined real API integration workflow (auth, patient/pregnancy CRUD, upload without scale, review queue, review, reports, staff and organization isolation). Compilation and required-route preflight passed. The container has no Windows local database, checkpoint, HC18 files or frontend node_modules. Full TypeScript typecheck, production build, browser acceptance, actual inference, full authorization/account-recovery completion and clinical validation remain unverified or incomplete. A complete hosted clinical SaaS is not claimed.
