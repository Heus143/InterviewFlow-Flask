
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime


db = SQLAlchemy()


# =========================================
# USER MODEL
# =========================================

class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    password = db.Column(db.String(255), nullable=False)

    role = db.Column(db.String(20), nullable=False)

    phone = db.Column(db.String(20))

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    jobs = db.relationship(
        "Job",
        backref="recruiter",
        lazy=True,
        cascade="all, delete-orphan"
    )

    applications = db.relationship(
        "Application",
        backref="candidate",
        lazy=True,
        cascade="all, delete-orphan",
        foreign_keys="Application.candidate_id"
    )

    notifications = db.relationship(
        "Notification",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )


# =========================================
# PASSWORD RESET TOKEN MODEL
# =========================================

class PasswordResetToken(db.Model):

    __tablename__ = "password_reset_tokens"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    # Store only the hash of the generated token
    token_hash = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    used_at = db.Column(
        db.DateTime,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship(
        "User",
        backref=db.backref(
            "password_reset_tokens",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )


# =========================================
# JOB MODEL
# =========================================

class Job(db.Model):

    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)

    recruiter_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    title = db.Column(db.String(150), nullable=False)

    company = db.Column(db.String(150), nullable=False)

    location = db.Column(db.String(150))

    job_type = db.Column(db.String(50))

    salary = db.Column(db.String(100))

    vacancies = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    description = db.Column(db.Text, nullable=False)

    skills = db.Column(db.Text)

    deadline = db.Column(db.Date)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )

    applications = db.relationship(
        "Application",
        backref="job",
        lazy=True,
        cascade="all, delete-orphan"
    )

    interview_rounds = db.relationship(
        "JobInterviewRound",
        backref="job",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="JobInterviewRound.round_number"
    )


# =========================================
# JOB INTERVIEW ROUND MODEL
# =========================================

class JobInterviewRound(db.Model):

    __tablename__ = "job_interview_rounds"

    id = db.Column(db.Integer, primary_key=True)

    job_id = db.Column(
        db.Integer,
        db.ForeignKey("jobs.id"),
        nullable=False
    )

    round_number = db.Column(
        db.Integer,
        nullable=False
    )

    round_name = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    __table_args__ = (
        db.UniqueConstraint(
            "job_id",
            "round_number",
            name="unique_job_interview_round"
        ),
    )


# =========================================
# APPLICATION MODEL
# =========================================

class Application(db.Model):

    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)

    candidate_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    job_id = db.Column(
        db.Integer,
        db.ForeignKey("jobs.id"),
        nullable=False
    )

    resume = db.Column(
        db.String(255),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="Applied",
        nullable=False
    )

    applied_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    __table_args__ = (
        db.UniqueConstraint(
            "candidate_id",
            "job_id",
            name="unique_candidate_job_application"
        ),
    )

    interviews = db.relationship(
        "Interview",
        backref="application",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="Interview.round_number"
    )

    job_offer = db.relationship(
        "JobOffer",
        backref="application",
        uselist=False,
        lazy=True,
        cascade="all, delete-orphan"
    )


# =========================================
# INTERVIEW MODEL
# =========================================

class Interview(db.Model):

    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)

    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id"),
        nullable=False
    )

    job_round_id = db.Column(
        db.Integer,
        db.ForeignKey("job_interview_rounds.id"),
        nullable=True
    )

    round_number = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    round_label = db.Column(
        db.String(50),
        nullable=True
    )

    round_name = db.Column(
        db.String(100),
        nullable=False,
        default="Technical Round"
    )

    interview_date = db.Column(
        db.DateTime,
        nullable=False
    )

    interview_mode = db.Column(db.String(50))

    meeting_link = db.Column(db.String(255))

    status = db.Column(
        db.String(30),
        default="Scheduled",
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    job_round = db.relationship(
        "JobInterviewRound",
        backref="scheduled_interviews"
    )

    feedback = db.relationship(
        "Feedback",
        backref="interview",
        uselist=False,
        lazy=True,
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "application_id",
            "round_number",
            name="unique_application_interview_round"
        ),
    )


# =========================================
# FEEDBACK MODEL
# =========================================

class Feedback(db.Model):

    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)

    interview_id = db.Column(
        db.Integer,
        db.ForeignKey("interviews.id"),
        nullable=False,
        unique=True
    )

    rating = db.Column(db.Integer)

    comments = db.Column(db.Text)

    decision = db.Column(db.String(30))

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================
# JOB OFFER MODEL
# =========================================

class JobOffer(db.Model):

    __tablename__ = "job_offers"

    id = db.Column(db.Integer, primary_key=True)

    application_id = db.Column(
        db.Integer,
        db.ForeignKey("applications.id"),
        nullable=False,
        unique=True
    )

    designation = db.Column(
        db.String(150),
        nullable=False
    )

    offered_salary = db.Column(
        db.String(100),
        nullable=False
    )

    joining_date = db.Column(db.Date)

    expiry_date = db.Column(db.Date)

    offer_letter = db.Column(db.String(255))

    additional_terms = db.Column(db.Text)

    status = db.Column(
        db.String(30),
        default="Pending",
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    responded_at = db.Column(db.DateTime)


# =========================================
# NOTIFICATION MODEL
# =========================================

class Notification(db.Model):

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    message = db.Column(
        db.String(255),
        nullable=False
    )

    is_read = db.Column(
        db.Boolean,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
