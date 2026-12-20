
import re
import secrets
import hashlib

from functools import wraps
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from flask_mail import Message

from models import db, User, PasswordResetToken


# =========================================
# AUTH BLUEPRINT
# =========================================

auth = Blueprint("auth", __name__)


# =========================================
# ROLE-BASED ACCESS DECORATOR
# =========================================

def role_required(*roles):

    def decorator(function):

        @wraps(function)
        @login_required
        def wrapper(*args, **kwargs):

            if current_user.role not in roles:

                flash(
                    "You are not authorized to access this page.",
                    "danger"
                )

                return redirect(url_for("home"))

            return function(*args, **kwargs)

        return wrapper

    return decorator


# =========================================
# PASSWORD RESET TOKEN HELPERS
# =========================================

def generate_reset_token():

    return secrets.token_urlsafe(32)


def hash_reset_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def get_valid_reset_token(token):

    token_hash = hash_reset_token(token)

    reset_record = PasswordResetToken.query.filter_by(
        token_hash=token_hash,
        used_at=None
    ).first()

    if not reset_record:
        return None

    if reset_record.expires_at <= datetime.utcnow():
        return None

    return reset_record


# =========================================
# USER REGISTRATION
# =========================================

@auth.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        phone = request.form.get(
            "phone", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        role = request.form.get(
            "role", ""
        ).strip().lower()

        # Required fields
        if not all([
            name,
            email,
            password,
            confirm_password,
            role
        ]):

            flash(
                "Please fill in all required fields.",
                "danger"
            )

            return render_template("auth/register.html")

        # Name validation
        if len(name) > 100:

            flash(
                "Name cannot exceed 100 characters.",
                "danger"
            )

            return render_template("auth/register.html")

        # Email validation
        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        if not re.match(email_pattern, email):

            flash(
                "Please enter a valid email address.",
                "danger"
            )

            return render_template("auth/register.html")

        if len(email) > 120:

            flash(
                "Email cannot exceed 120 characters.",
                "danger"
            )

            return render_template("auth/register.html")

        # Phone validation
        if len(phone) > 20:

            flash(
                "Phone number cannot exceed 20 characters.",
                "danger"
            )

            return render_template("auth/register.html")

        # Role validation
        if role not in ["candidate", "recruiter"]:

            flash(
                "Invalid registration role. Please select Candidate or Recruiter.",
                "danger"
            )

            return render_template("auth/register.html")

        # Password validation
        if len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

            return render_template("auth/register.html")

        if len(password) > 128:

            flash(
                "Password cannot exceed 128 characters.",
                "danger"
            )

            return render_template("auth/register.html")

        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "danger"
            )

            return render_template("auth/register.html")

        # Existing account check
        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash(
                "An account with this email already exists.",
                "warning"
            )

            return render_template("auth/register.html")

        # Create user
        user = User(
            name=name,
            email=email,
            phone=phone,
            password=generate_password_hash(password),
            role=role
        )

        try:

            db.session.add(user)

            db.session.commit()

            flash(
                "Registration successful! Please log in.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except Exception:

            db.session.rollback()

            current_app.logger.exception(
                "User registration failed"
            )

            flash(
                "Registration failed. Please try again.",
                "danger"
            )

    return render_template("auth/register.html")


# =========================================
# USER LOGIN
# =========================================

@auth.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        role = request.form.get(
            "role", ""
        ).strip().lower()

        if not email or not password or not role:

            flash(
                "Please enter your email, password and account type.",
                "danger"
            )

            return render_template("auth/login.html")

        if role not in ["candidate", "recruiter"]:

            flash(
                "Invalid account type. Please select Candidate or Recruiter.",
                "danger"
            )

            return render_template("auth/login.html")

        user = User.query.filter_by(
            email=email
        ).first()

        if (
            user
            and check_password_hash(user.password, password)
        ):

            if user.role != role:

                flash(
                    "Please select the correct account type.",
                    "danger"
                )

                return render_template("auth/login.html")

            login_user(
                user,
                remember=True
            )

            flash(
                f"Welcome back, {user.name}!",
                "success"
            )

            if user.role == "recruiter":

                return redirect(
                    url_for("recruiter.dashboard")
                )

            elif user.role == "candidate":

                return redirect(
                    url_for("candidate.dashboard")
                )

            logout_user()

            flash(
                "Invalid account role.",
                "danger"
            )

        else:

            flash(
                "Invalid email or password.",
                "danger"
            )

    return render_template("auth/login.html")


# =========================================
# USER LOGOUT
# =========================================

@auth.route("/logout")
@login_required
def logout():

    logout_user()

    flash(
        "You have been logged out successfully.",
        "info"
    )

    return redirect(url_for("auth.login"))


# =========================================
# FORGOT PASSWORD
# =========================================

@auth.route(
    "/forgot-password",
    methods=["GET", "POST"]
)
def forgot_password():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        if (
            email
            and len(email) <= 120
            and re.match(email_pattern, email)
        ):

            user = User.query.filter_by(
                email=email
            ).first()

            if user and user.role in ["candidate", "recruiter"]:

                try:

                    # Invalidate previous unused tokens
                    old_tokens = PasswordResetToken.query.filter_by(
                        user_id=user.id,
                        used_at=None
                    ).all()

                    for old_token in old_tokens:

                        old_token.used_at = datetime.utcnow()

                    # Generate secure token
                    token = generate_reset_token()

                    token_hash = hash_reset_token(token)

                    reset_record = PasswordResetToken(
                        user_id=user.id,
                        token_hash=token_hash,
                        expires_at=(
                            datetime.utcnow()
                            + timedelta(minutes=30)
                        )
                    )

                    db.session.add(reset_record)

                    db.session.commit()

                    # Generate reset path
                    reset_path = url_for(
                        "auth.reset_password",
                        token=token,
                        _external=False
                    )

                    # IMPORTANT:
                    # Use laptop IP for both laptop and mobile
                    # Both devices must be on the same Wi-Fi.
                    reset_url = (
                        f"http://192.168.1.26:5000{reset_path}"
                    )

                    # Get Flask-Mail
                    mail = current_app.extensions.get("mail")

                    if not mail:

                        raise RuntimeError(
                            "Mail service is not configured."
                        )

                    # Send reset email
                    message = Message(
                        subject="InterviewFlow - Password Reset",
                        recipients=[user.email],
                        body=(
                            f"Hello {user.name},\n\n"
                            "We received a request to reset your "
                            "InterviewFlow account password.\n\n"
                            "Click the link below to reset your password:\n\n"
                            f"{reset_url}\n\n"
                            "This link expires in 30 minutes and can "
                            "only be used once.\n\n"
                            "If you did not request this password reset, "
                            "please ignore this email.\n\n"
                            "Regards,\n"
                            "InterviewFlow Team"
                        )
                    )

                    mail.send(message)

                except Exception:

                    db.session.rollback()

                    current_app.logger.exception(
                        "Password reset email failed"
                    )

        # Generic response
        flash(
            "If an account exists for that email, "
            "password reset instructions will be sent.",
            "info"
        )

        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


# =========================================
# RESET PASSWORD
# =========================================

@auth.route(
    "/reset-password/<token>",
    methods=["GET", "POST"]
)
def reset_password(token):

    # Do not redirect authenticated users.
    # Reset link should work even if a session is active.

    reset_record = get_valid_reset_token(token)

    if not reset_record:

        flash(
            "The password reset link is invalid, expired or already used.",
            "danger"
        )

        return redirect(url_for("auth.forgot_password"))

    user = db.session.get(
        User,
        reset_record.user_id
    )

    if not user or user.role not in ["candidate", "recruiter"]:

        flash(
            "The password reset link is invalid.",
            "danger"
        )

        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not password or not confirm_password:

            flash(
                "Please enter and confirm your new password.",
                "danger"
            )

        elif len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

        elif len(password) > 128:

            flash(
                "Password cannot exceed 128 characters.",
                "danger"
            )

        elif password != confirm_password:

            flash(
                "Passwords do not match.",
                "danger"
            )

        else:

            try:

                # Update password
                user.password = generate_password_hash(password)

                # Mark current token as used
                reset_record.used_at = datetime.utcnow()

                # Invalidate all other unused tokens
                other_tokens = PasswordResetToken.query.filter(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.id != reset_record.id,
                    PasswordResetToken.used_at.is_(None)
                ).all()

                for other_token in other_tokens:

                    other_token.used_at = datetime.utcnow()

                db.session.commit()

                flash(
                    "Password reset successfully. Please log in with your new password.",
                    "success"
                )

                return redirect(url_for("auth.login"))

            except Exception:

                db.session.rollback()

                current_app.logger.exception(
                    "Password reset failed"
                )

                flash(
                    "Unable to reset password. Please try again.",
                    "danger"
                )

    return render_template(
        "auth/reset_password.html"
    )
