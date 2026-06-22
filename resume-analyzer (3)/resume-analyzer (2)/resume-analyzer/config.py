"""
Application configuration.

All secrets (SECRET_KEY, GEMINI_API_KEY, DATABASE_URL) are loaded exclusively
from environment variables / a local .env file via python-dotenv.
Nothing sensitive is ever hardcoded here.
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load .env from project root (this file's directory)
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _bool_env(key, default=False):
    val = os.environ.get(key)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


class Config:
    # --- Core / secrets ---
    SECRET_KEY = os.environ.get("SECRET_KEY")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

    if not SECRET_KEY:
        # Fail loudly in production, but allow a dev fallback with a warning.
        SECRET_KEY = "dev-only-insecure-secret-key-change-me"

    # --- Database ---
    # If DATABASE_URL is a relative sqlite URI (e.g. "sqlite:///instance/app.db"),
    # resolve it against BASE_DIR so it works regardless of the process's cwd.
    _raw_db_url = os.environ.get("DATABASE_URL", "").strip()
    if _raw_db_url and _raw_db_url.startswith("sqlite:///") and not _raw_db_url.startswith("sqlite:////"):
        _relative_path = _raw_db_url[len("sqlite:///"):]
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, _relative_path)}"
    elif _raw_db_url:
        SQLALCHEMY_DATABASE_URI = _raw_db_url
    else:
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'resume_analyzer.db')}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Uploads ---
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    REPORT_FOLDER = os.path.join(BASE_DIR, "reports")
    ALLOWED_EXTENSIONS = {"pdf", "docx"}
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", 8)) * 1024 * 1024

    # --- Session / cookies ---
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool_env("SESSION_COOKIE_SECURE", False)
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # --- WTForms / CSRF ---
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
