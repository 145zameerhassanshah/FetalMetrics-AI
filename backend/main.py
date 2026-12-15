# ============================================================
# FetalMetrics AI - Application Entry Point
# ============================================================

from fastapi import (
    FastAPI,
    File,
    Form,
    UploadFile,
    Depends,
    Request,
)

from fastapi.middleware.cors import CORSMiddleware


# Application Configuration

from backend.config.app import app_config


# AI Engine

from backend.ai.config import MODEL_CODE
from backend.ai.model_registry import model_state
from backend.ai.inference.service import run_inference


# Authentication and Security

from backend.routes.auth.router import router as auth_router
from backend.middleware.research_access import require_research_user
from backend.middleware.csrf import verify_request_origin


# Application Modules

from backend.modules.dashboard.router import router as dashboard_router
from backend.modules.profile.router import router as profile_router
from backend.modules.patients.router import router as patients_router


# Ultrasound Management

from backend.modules.ultrasounds.router import (
    create_studies_router,
)

from backend.modules.ultrasounds.examination_router import (
    create_examination_router,
)

from backend.modules.ultrasounds.examination_lifespan import (
    application_lifespan,
)


# Research Module

from backend.research.router import router as research_router


# ============================================================
# APPLICATION INITIALIZATION
# ============================================================

app = FastAPI(
    title="FetalMetrics AI",
    description="Automated Fetal Ultrasound and Biometry System",
    version=app_config.VERSION,
    lifespan=application_lifespan,
)


# ============================================================
# CORS CONFIGURATION
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_config.ALLOWED_ORIGINS,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Content-Type",
        "Accept",
        "Authorization",
    ],
    allow_credentials=True,
)


# Never cache authenticated API data.
@app.middleware("http")
async def private_api_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "private, no-store, max-age=0"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response

# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health", tags=["System"])
def health():
    return {
        "status": "ok",
        "application": "FetalMetrics AI",
        "version": app_config.VERSION,
        "model": model_state.get("code", MODEL_CODE),
        "checkpoint_sha256": model_state.get("checkpoint_sha256"),
        "model_loaded": "model" in model_state,
        "checkpoint_epoch": model_state.get("epoch"),
        "secondary_checkpoint_sha256": model_state.get("secondary", {}).get("checkpoint_sha256"),
        "dashboard_api": True,
        "patients_api": True,
        "profile_api": True,
        "examinations_api": True,
        "studies_api": True,
        "research_api": True,
        "clinical_use": False,
    }


# ============================================================
# EXISTING AI ANALYSIS ENDPOINT
# ============================================================

@app.post(
    "/analyze",
    tags=["AI Analysis"],
    dependencies=[
        Depends(require_research_user),
        Depends(verify_request_origin),
    ],
)
async def analyze(
    file: UploadFile = File(...),
    pixel_size_mm: float = Form(..., gt=0),
):
    return await run_inference(
        file=file,
        pixel_size_mm=pixel_size_mm,
    )


# ============================================================
# AUTHENTICATION ROUTES
# ============================================================

app.include_router(auth_router)
from backend.modules.accounts.router import router as accounts_router
app.include_router(accounts_router)


# ============================================================
# DASHBOARD ROUTES
# ============================================================

app.include_router(dashboard_router)


# ============================================================
# PROFILE MANAGEMENT ROUTES
# ============================================================

app.include_router(profile_router)


# ============================================================
# PATIENT MANAGEMENT ROUTES
# ============================================================

app.include_router(patients_router)


# ============================================================
# PATIENT-LINKED ULTRASOUND EXAMINATIONS
# ============================================================

app.include_router(
    create_examination_router(
        run_inference
    )
)


# ============================================================
# EXISTING RESEARCH STUDIES
# ============================================================

app.include_router(
    create_studies_router(
        run_inference
    ),
    dependencies=[
        Depends(require_research_user),
        Depends(verify_request_origin),
    ],
)


# ============================================================
# AI RESEARCH ROUTES
# ============================================================

app.include_router(
    research_router,
    dependencies=[
        Depends(require_research_user),
    ],
)

from backend.modules.ultrasounds.review_router import router as review_router
app.include_router(review_router)

from backend.modules.staff.router import router as staff_router
app.include_router(staff_router)

from backend.modules.ultrasounds.workflow_router import router as workflow_router
app.include_router(workflow_router)

from backend.modules.access.router import router as access_router
app.include_router(access_router)
from backend.modules.notifications.router import router as notification_router
app.include_router(notification_router)
from backend.modules.backups.router import router as backups_router
app.include_router(backups_router)
from backend.modules.assistant.router import router as assistant_router
import utils.transport
import utils.session
app.include_router(assistant_router)
