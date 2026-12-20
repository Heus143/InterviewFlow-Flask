
import os

from dotenv import load_dotenv

# Load environment variables before importing Config
load_dotenv()

from flask import Flask, render_template
from flask_login import LoginManager, current_user
from flask_mail import Mail

from config import Config
from models import db, User, Notification

from routes.auth import auth
from routes.recruiter import recruiter
from routes.candidate import candidate
from routes.notification import notifications


# =====================================
# FLASK APPLICATION INITIALIZATION
# =====================================

app = Flask(__name__)

app.config.from_object(Config)


# =====================================
# DATABASE INITIALIZATION
# =====================================

db.init_app(app)


# =====================================
# EMAIL INITIALIZATION
# =====================================

mail = Mail(app)


# =====================================
# LOGIN MANAGER INITIALIZATION
# =====================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "auth.login"

login_manager.login_message = "Please log in to continue."

login_manager.login_message_category = "warning"


# =====================================
# LOAD LOGGED-IN USER
# =====================================

@login_manager.user_loader
def load_user(user_id):

    try:

        return db.session.get(
            User,
            int(user_id)
        )

    except (ValueError, TypeError):

        return None


# =====================================
# GLOBAL UNREAD NOTIFICATION COUNT
# =====================================

@app.context_processor
def inject_notification_count():

    unread_count = 0

    if current_user.is_authenticated:

        unread_count = (
            Notification.query
            .filter_by(
                user_id=current_user.id,
                is_read=False
            )
            .count()
        )

    return {
        "unread_count": unread_count
    }


# =====================================
# REGISTER BLUEPRINTS
# =====================================

app.register_blueprint(auth)

app.register_blueprint(recruiter)

app.register_blueprint(candidate)

app.register_blueprint(notifications)


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================
# 404 ERROR HANDLER
# =====================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template("404.html"), 404


# =====================================
# 500 ERROR HANDLER
# =====================================

@app.errorhandler(500)
def internal_server_error(error):

    db.session.rollback()

    return render_template("500.html"), 500


# =====================================
# CREATE UPLOAD DIRECTORIES
# =====================================

os.makedirs(
    app.config["UPLOAD_FOLDER"],
    exist_ok=True
)

os.makedirs(
    app.config["OFFER_UPLOAD_FOLDER"],
    exist_ok=True
)


# =====================================
# APPLICATION STARTUP
# =====================================

if __name__ == "__main__":

    with app.app_context():

        # Creates missing tables only.
        # Existing database records are preserved.
        db.create_all()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=os.environ.get(
            "FLASK_DEBUG",
            "True"
        ).lower() == "true"
    )
