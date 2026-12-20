
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Detect Vercel deployment
IS_VERCEL = os.environ.get("VERCEL") == "1"


class Config:

    # =====================================
    # APPLICATION SECURITY
    # =====================================

    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "interviewflow-local-development-secret"
    )

    PASSWORD_RESET_TIMEOUT = 1800

    # =====================================
    # DATABASE CONFIGURATION
    # =====================================

    DATABASE_URL = os.environ.get("DATABASE_URL")

    if DATABASE_URL:

        # Use psycopg 3 driver with SQLAlchemy
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgres://",
                "postgresql+psycopg://",
                1
            )

        elif DATABASE_URL.startswith("postgresql://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgresql://",
                "postgresql+psycopg://",
                1
            )

        SQLALCHEMY_DATABASE_URI = DATABASE_URL

    elif IS_VERCEL:

        # Neon PostgreSQL URL must be configured in Vercel.
        raise RuntimeError(
            "DATABASE_URL environment variable is missing. "
            "Configure your Neon PostgreSQL connection in Vercel."
        )

    else:

        # Local development database
        SQLALCHEMY_DATABASE_URI = (
            "sqlite:///" + os.path.join(
                BASE_DIR,
                "instance",
                "interviewflow_temp.db"
            )
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True
    }

    # =====================================
    # UPLOAD CONFIGURATION
    # =====================================

    if IS_VERCEL:

        # Vercel temporary writable directory.
        # Files stored here are NOT permanent.
        UPLOAD_BASE_DIR = "/tmp/interviewflow_uploads"

    else:

        UPLOAD_BASE_DIR = os.path.join(
            BASE_DIR,
            "static",
            "uploads"
        )

    UPLOAD_FOLDER = os.path.join(
        UPLOAD_BASE_DIR,
        "resumes"
    )

    OFFER_UPLOAD_FOLDER = os.path.join(
        UPLOAD_BASE_DIR,
        "offers"
    )

    # =====================================
    # FILE VALIDATION
    # =====================================

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    ALLOWED_EXTENSIONS = {"pdf"}

    # =====================================
    # EMAIL CONFIGURATION
    # =====================================

    MAIL_SERVER = os.environ.get(
        "MAIL_SERVER",
        "smtp.gmail.com"
    )

    MAIL_PORT = int(
        os.environ.get("MAIL_PORT", 587)
    )

    MAIL_USE_TLS = True

    MAIL_USE_SSL = False

    MAIL_USERNAME = os.environ.get(
        "MAIL_USERNAME",
        ""
    )

    MAIL_PASSWORD = os.environ.get(
        "MAIL_PASSWORD",
        ""
    )

    MAIL_DEFAULT_SENDER = MAIL_USERNAME

    MAIL_TIMEOUT = 20

    # =====================================
    # SESSION CONFIGURATION
    # =====================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.environ.get(
            "SESSION_COOKIE_SECURE",
            "True" if IS_VERCEL else "False"
        ).lower() == "true"
    )


# =====================================
# CREATE REQUIRED DIRECTORIES
# =====================================

if IS_VERCEL:

    # Only create directories in Vercel's writable /tmp.
    os.makedirs(
        Config.UPLOAD_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        Config.OFFER_UPLOAD_FOLDER,
        exist_ok=True
    )

else:

    # Local development directories only.
    os.makedirs(
        os.path.join(BASE_DIR, "instance"),
        exist_ok=True
    )

    os.makedirs(
        Config.UPLOAD_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        Config.OFFER_UPLOAD_FOLDER,
        exist_ok=True
    )
