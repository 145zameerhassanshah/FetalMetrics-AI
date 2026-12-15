import os
from pathlib import Path


import utils.transport
import utils.session
ROOT_DIR = Path(__file__).resolve().parents[2]


class AppConfig:
    NAME = "FetalMetrics-AI"
    VERSION = "0.4.0"

    ENVIRONMENT = os.getenv(
        "FM_APP_ENV",
        "development",
    )

    API_PREFIX = "/api/v1"
    DEBUG = ENVIRONMENT == "development"

    ALLOWED_ORIGINS = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


app_config = AppConfig()