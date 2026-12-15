# FetalMetrics AI

**Local-First Fetal Ultrasound Analysis, Automated Head Circumference Measurement & Reliability-Aware Error Screening**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![DICOM](https://img.shields.io/badge/DICOM-Limited_Support-00897B)
![CPU](https://img.shields.io/badge/Inference-Local_CPU-blue)
![Build](https://img.shields.io/badge/Frontend_Build-Passed-brightgreen)


## Overview

**FetalMetrics AI** automatically estimates fetal head circumference (HC) from 2D ultrasound images using locally trained CSM segmentation models, OpenCV ellipse fitting and verified physical pixel spacing. A dual-model screening pipeline checks measurement agreement, mask overlap, technical geometry and reflection stability before presenting an experimental measurement. If calibration is unavailable or screening fails, the system withholds the physical measurement.

The application integrates a Next.js workspace, FastAPI backend, SQLite persistence, patient-linked examinations, image visualization, independent review facilities and printable reports. No external AI inference service is required.

### Key Capabilities

- **Multi-format ultrasound intake:** PNG, JPEG and supported single-frame DICOM; image validation, SHA-256 integrity metadata and original-file preservation.
- **Local dual-model inference:** CSM Base and CSM Enhanced, independently trained variants of the same lightweight architecture; CPU-based PyTorch segmentation.
- **Automated HC calculation:** Contour extraction, ellipse fitting and circumference estimation using verified isotropic physical scale.
- **Reliability-aware screening:** Inter-model HC agreement, segmentation overlap, technical quality and horizontal reflection consistency; no unvalidated confidence probability.
- **Physical calibration:** Exact HC18 reference lookup, supported DICOM ultrasound region metadata and authorized clinician-confirmed raster ruler calibration.
- **Patient and examination workspace:** Patient, pregnancy and fetus records, ultrasound history and measurement comparison.
- **Explainable visualization:** Original image, AI outline, side-by-side display, zoom, brightness, contrast and grayscale inversion.
- **Human-in-the-loop review:** Independent confirm/correct/reject facilities, review history and separate AI and reviewer measurements.
- **Administration:** Authentication, role-based policies, staff management, account recovery, notifications, activity history and backup/restore facilities.
- **Reporting:** Printable measurement reports with image evidence, model identity, physical scale, screening results and review status.

## Architecture & Workflows

### System Architecture

```mermaid
flowchart LR
    U["Admin / Clinician / Researcher"] --> UI["Next.js + React + TypeScript<br/>Landing page and workspaces"]
    UI <-->|Local REST API| API["FastAPI<br/>Authentication and authorization"]
    API --> EX["Patient and examination services"]
    API --> ADM["Accounts, permissions and activity"]
    EX --> IN["Image validation and calibration"]
    IN --> AI["PyTorch CSM-DUAL<br/>Segmentation and screening"]
    AI --> GEO["OpenCV ellipse fitting<br/>Physical HC estimation"]
    GEO --> EX
    EX --> DB[("SQLite<br/>Patients, scans and results")]
    ADM --> DB
    EX --> FS[("Local original images and overlays")]
    CK[("Local model checkpoints")] --> AI
    EX --> REV["Independent review and report data"]
    REV --> UI
    UI --> PDF["Browser PDF printing"]
```

### End-to-End Application Workflow

```mermaid
flowchart TD
    A["Public landing page"] --> B["Sign in"]
    B --> C{"Role and permission checks"}
    C -->|Authorized administration| D["User and workspace management"]
    C -->|Authorized examination access| E["Select patient, pregnancy and fetus"]
    C -->|Authorized research access| R["Research workspace"]
    C -->|Denied| X["Reject unauthorized operation"]
    E --> F["Create examination and upload ultrasound"]
    F --> G["Validate and preserve original image"]
    G --> H{"Verified physical scale available?"}
    H -->|No| I["Scale unavailable: no HC"]
    H -->|Yes| J["Local dual-model inference and screening"]
    J --> K{"Technical screening passed?"}
    K -->|Yes| L["Experimental HC and AI outline"]
    K -->|No| M["Measurement withheld with reasons"]
    I --> N["Persist examination outcome"]
    L --> N
    M --> N
    N --> O["Inspect evidence and independent review"]
    O --> P["Printable report and history"]
```

### Dual-Model AI Measurement Pipeline

```mermaid
flowchart TD
    A["Validated grayscale ultrasound<br/>Verified mm per pixel"] --> B["CSM Base<br/>Direct resize preprocessing"]
    A --> C["CSM Enhanced<br/>Aspect-preserving preprocessing"]
    B --> D["Primary segmentation mask"]
    C --> E["Secondary segmentation mask"]
    D --> F["Restore original image coordinates"]
    E --> G["Restore original image coordinates"]
    F --> H["Largest contour and ellipse fit"]
    G --> I["Largest contour and ellipse fit"]
    H --> J["Primary HC in millimetres"]
    I --> K["Secondary HC in millimetres"]
    J --> L["Dual-model reliability screening"]
    K --> L
    F --> L
    G --> L
    A --> M["Horizontal reflection and repeat inference"]
    M --> L
    L --> N{"All required checks pass?"}
    N -->|Yes| O["Present primary HC and outline<br/>Independent verification required"]
    N -->|No| P["Withhold measurement"]
```

### Reliability-Aware Decision Workflow

```mermaid
flowchart TD
    A["Two model outputs and physical scale"] --> B{"Both measurements finite and positive?"}
    B -->|No| W["Withhold HC and record reasons"]
    B -->|Yes| C{"Inter-model HC agreement?"}
    C -->|No| W
    C -->|Yes| D{"Segmentation overlap acceptable?"}
    D -->|No| W
    D -->|Yes| E{"Technical geometry and image checks pass?"}
    E -->|No| W
    E -->|Yes| F{"Reflection stability passes for both models?"}
    F -->|No| W
    F -->|Yes| G["Experimental primary measurement available"]
    G --> H["Independent human verification"]
    W --> I["Inspect source image or obtain independent measurement"]
```

The diagram represents the logical screening requirements, not necessarily their execution order. Agreement does not establish anatomical correctness, clinical accuracy or a guaranteed error bound. Both models can agree on an incorrect measurement.

### DICOM Processing & Calibration

```mermaid
flowchart TD
    A["Original ultrasound DICOM"] --> B{"Supported single-frame grayscale representation?"}
    B -->|No| X["Reject unsupported or invalid input"]
    B -->|Yes| C["pydicom decode and SHA-256 metadata"]
    C --> D["Preserve original DICOM"]
    C --> E["Extract pixel data and generate PNG representation"]
    C --> F["Read ultrasound region calibration metadata"]
    F --> G{"Supported region, units and equal positive axes?"}
    G -->|No| H["Scale unavailable: preserve image without HC"]
    G -->|Yes| I["Convert physical spacing to mm per pixel"]
    E --> J["Original image preview"]
    E --> K["Local inference with verified scale"]
    I --> K
    K --> L["Reliability screening"]
    L --> M["Experimental measurement or withheld outcome"]
    D --> N["Local examination record"]
    H --> N
    M --> N
```

Current DICOM scope is limited to supported uncompressed 8-bit grayscale single-frame ultrasound inputs and supported full-image region calibration. Genuine hospital-machine compatibility has not been independently established.

## Measurement Outcomes

| Outcome | System behaviour |
|---|---|
| Experimental Measurement Generated | Displays HC and outline for independent review |
| Measurement Withheld | Does not present an accepted HC when screening fails |
| Scale Unavailable | Preserves original image without guessing millimetres |
| Analysis Failed | Reports unsuccessful processing |

## Screenshots & Demonstration

Add privacy-reviewed screenshots under `docs/screenshots/` using the filenames below. Uncomment the corresponding Markdown image lines after the files exist.

### Public Landing Page
<!-- ![Landing page](docs/screenshots/01-landing-page.png) -->
### Administrator Dashboard
<!-- ![Administrator dashboard](docs/screenshots/02-admin-dashboard.png) -->
### Patient & Examination Workspace
<!-- ![Patient workspace](docs/screenshots/03-patient-workspace.png) -->
### Automated HC Measurement & AI Outline
<!-- ![Measurement](docs/screenshots/04-measurement.png) -->
### Reliability Screening & Missing Calibration
<!-- ![Withheld measurement](docs/screenshots/05-withheld.png) -->
<!-- ![Scale unavailable](docs/screenshots/06-scale-unavailable.png) -->
### Independent Review & PDF Report
<!-- ![Review](docs/screenshots/07-review.png) -->
<!-- ![Report](docs/screenshots/08-report.png) -->

**Demonstration video:** Pending final recording and publication.

## Testing & Functional Evidence

| Verification | Observed result |
|---|---|
| DICOM reader unit tests | 11/11 passed |
| Calibrated DICOM fixture | 304.9 mm experimental HC |
| Disagreement fixture | 35.4 mm model disagreement; measurement withheld |
| Missing-scale fixture | Scale unavailable; no physical HC |
| Original DICOM preview and PDF outline | Verified |
| DICOM report provenance | CSM-DUAL, 0.235857 mm/px |
| SQLite migration | 13 existing image records preserved, 3 indexes restored |
| Database integrity and foreign-key checks | Passed |
| Next.js production build and TypeScript | Passed; 26/26 static pages generated |

DICOM functional tests used generated wrappers of research ultrasound images, not independent hospital-machine exports. These are functional verification results, not clinical validation or accuracy claims. Comprehensive role-based acceptance, fresh raster regression, saved-report review and clean-install testing remain pending. Detailed unpublished academic experiments are maintained separately.

## Project Structure

```text
FetalMetrics-AI/
├── backend/
│   ├── ai/                    # Calibration, geometry, inference, dual screening
│   │   ├── clinical_input/    # DICOM reader
│   │   ├── geometry/
│   │   └── inference/
│   ├── config/                # Application configuration
│   ├── database/migrations/   # Alembic migrations
│   ├── middleware/            # Authentication and access middleware
│   ├── models/                # Database models
│   ├── modules/               # Patients, scans, review, accounts, administration
│   ├── research/              # Application research workspace services
│   ├── tests/                 # Backend test modules
│   └── main.py                # FastAPI entry point
├── frontend/
│   ├── public/
│   ├── src/app/               # Next.js routes and pages
│   ├── src/components/
│   ├── src/features/          # Modular workspace interfaces
│   ├── src/services/          # API client and UI services
│   └── package.json
├── scripts/                   # Setup utilities, training and evaluation
├── docs/                      # Technical documentation
├── requirements-app.txt
├── requirements-lock.txt
├── requirements-evaluation.txt
├── alembic.ini
├── setup.ps1                  # Setup entry point; validation pending
├── start.ps1                  # Startup entry point; validation pending
└── README.md
```

## Prerequisites

- Windows PowerShell, Git, compatible Python, Node.js and npm.
- Local CSM Base and Enhanced checkpoints, runtime configuration and any required architecture dependencies.
- Initialized SQLite database with DICOM-compatible schema.

## Quick Start (Windows PowerShell)

The following commands describe the existing development workflow. The initial repository excludes local checkpoints, datasets, databases and external source assets; a fresh clone is not yet a standalone runnable distribution. Provision approved runtime assets and initialize the database before startup. The automated setup/start scripts and reusable DICOM schema migration require final verification.

```powershell
git clone https://github.com/145zameerhassanshah/FetalMetrics-AI.git
cd FetalMetrics-AI
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-app.txt
cd frontend
npm ci
cd ..
```

**Backend — project root, after runtime provisioning:**

```powershell
$env:FM_MODEL = "CSM-DUAL"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Frontend — separate terminal:**

```powershell
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). API schema: [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

### Testing & Production Build

```powershell
python -m unittest backend.tests.test_dicom_reader -v
python -m compileall -q backend
cd frontend
npm run build
```

## Privacy, Limitations & Attribution

- Local inference and storage; no external AI inference service required.
- Patient data, local databases, credentials, private research and training outputs are excluded from distribution.
- Technical screening is not a calibrated error-risk probability and does not guarantee anatomical correctness. The original proposed separate error-risk predictor was replaced by dual-model screening.
- No validated anatomical plane detector, independent clinical validation or completed independent security audit.
- Dataset: [HC18 fetal head circumference dataset](https://doi.org/10.5281/zenodo.1327317).
- Architecture credit: [CSM for fetal HC measurement](https://github.com/ApeMocker/CSM-for-fetal-HC-measurement). Base and Enhanced checkpoints were trained locally; the original architecture is not claimed as a new invention.


---

**FetalMetrics AI — Intelligent Measurement. Reliability-Aware Screening.**  
