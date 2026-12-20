
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:

    # =====================================
    # APPLICATION SECURITY
    # =====================================

    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "interviewflow-secure-secret-key-change-later"
    )

    # Password reset token expiry: 30 minutes
    PASSWORD_RESET_TIMEOUT = 1800

    # =====================================
    # DATABASE CONFIGURATION
    # =====================================

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(
            BASE_DIR,
            "instance",
            "interviewflow_temp.db"
        )
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # =====================================
    # RESUME UPLOAD CONFIGURATION
    # =====================================

    UPLOAD_FOLDER = os.path.join(
        BASE_DIR,
        "static",
        "uploads",
        "resumes"
    )

    # =====================================
    # OFFER LETTER UPLOAD CONFIGURATION
    # =====================================

    OFFER_UPLOAD_FOLDER = os.path.join(
        BASE_DIR,
        "static",
        "uploads",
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

    MAIL_DEFAULT_SENDER = os.environ.get(
        "MAIL_USERNAME",
        ""
    )

    MAIL_TIMEOUT = 20

    # =====================================
    # SESSION CONFIGURATION
    # =====================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.environ.get(
            "SESSION_COOKIE_SECURE",
            "False"
        ).lower() == "true"
    )


# =====================================
# CREATE REQUIRED DIRECTORIES
# =====================================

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
