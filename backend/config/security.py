import os
from backend.config.app import app_config

class SecurityConfig:
    COOKIE_NAME = "fm_session"
    SESSION_SECONDS = 8 * 3600
    IDLE_SECONDS = 30 * 60
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_MAX_LENGTH = 256
    LOGIN_WINDOW_SECONDS = 900
    LOGIN_MAX_ATTEMPTS = 5
    IP_MAX_ATTEMPTS = 30
    ALLOWED_ORIGINS = app_config.ALLOWED_ORIGINS
    SECURE_COOKIE = os.getenv("FM_SECURE_COOKIE", "0") == "1"

security_config = SecurityConfig()
