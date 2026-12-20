
import os
import uuid
from datetime import datetime, date

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    send_from_directory,
)
from flask_login import current_user
from sqlalchemy import or_

from models import (
    db,
    Job,
    Application,
    Interview,
    Notification,
    JobOffer,
)

from routes.auth import role_required


candidate = Blueprint(
    "candidate",
    __name__,
    url_prefix="/candidate",
)


# =========================================
# HELPER FUNCTIONS
# =========================================

def allowed_file(filename):
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() == "pdf"
    )


def validate_resume(file):
    if not file or not file.filename:
        return False, "Please select your resume."

    if not allowed_file(file.filename):
        return False, "Only PDF files are allowed."

    max_size = current_app.config.get(
        "MAX_CONTENT_LENGTH",
        5 * 1024 * 1024,
    )

    try:
        file.stream.seek(0, os.SEEK_END)
        file_size = file.stream.tell()
        file.stream.seek(0)

        if file_size == 0:
            return False, "The uploaded file is empty."

        if file_size > max_size:
            return False, "Resume must be smaller than 5 MB."

        # Verify the actual PDF signature instead of trusting MIME type.
        file_header = file.stream.read(5)
        file.stream.seek(0)

        if file_header != b"%PDF-":
            return False, "Invalid PDF file format."

    except (OSError, AttributeError):
        return False, "Unable to read the uploaded file."

    return True, None


def generate_resume_filename():
    return f"candidate_{current_user.id}_{uuid.uuid4().hex}.pdf"


def create_notification(user_id, message):
    notification = Notification(
        user_id=user_id,
        message=message,
    )
    db.session.add(notification)


def get_candidate_application(application_id):
    return Application.query.filter_by(
        id=application_id,
        candidate_id=current_user.id,
    ).first_or_404()


def get_candidate_offer(offer_id):
    return (
        JobOffer.query
        .join(Application)
        .filter(
            JobOffer.id == offer_id,
            Application.candidate_id == current_user.id,
        )
        .first_or_404()
    )


def get_job_vacancy_counts(job):
    total = job.vacancies or 1

    filled = Application.query.filter(
        Application.job_id == job.id,
        Application.status.in_(["Selected", "Hired"]),
    ).count()

    remaining = max(total - filled, 0)

    return total, filled, remaining


def get_upload_folder():
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


def expire_candidate_offers(applications):
    """Expire pending offers and notify both parties."""

    changed = False
    today = date.today()

    try:
        for application in applications:
            offer = application.job_offer

            if (
                offer
                and offer.status == "Pending"
                and offer.expiry_date
                and offer.expiry_date < today
            ):
                offer.status = "Expired"

                if application.status == "Offer Released":
                    application.status = "Selected"

                create_notification(
                    current_user.id,
                    f"Your job offer for {application.job.title} has expired.",
                )

                create_notification(
                    application.job.recruiter_id,
                    f"The offer for {application.job.title} sent to "
                    f"{current_user.name} has expired.",
                )

                changed = True

        if changed:
            db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Candidate offer expiry processing failed"
        )


# =========================================
# 1. CANDIDATE DASHBOARD
# =========================================

@candidate.route("/dashboard")
@role_required("candidate")
def dashboard():

    applications = (
        Application.query
        .filter_by(candidate_id=current_user.id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    expire_candidate_offers(applications)

    total_applications = len(applications)

    shortlisted = sum(
        application.status in [
            "Shortlisted",
            "Interview Scheduled",
            "Interview In Progress",
        ]
        for application in applications
    )

    selected = sum(
        application.status in [
            "Selected",
            "Offer Released",
            "Hired",
        ]
        for application in applications
    )

    rejected = sum(
        application.status in [
            "Rejected",
            "Not Shortlisted",
        ]
        for application in applications
    )

    interviews = (
        Interview.query
        .join(Application)
        .filter(Application.candidate_id == current_user.id)
        .order_by(
            Interview.interview_date.asc(),
            Interview.round_number.asc(),
        )
        .all()
    )

    upcoming_interviews = [
        interview
        for interview in interviews
        if (
            interview.interview_date
            and interview.interview_date >= datetime.now()
            and interview.status == "Scheduled"
        )
    ]

    recent_jobs = (
        Job.query
        .filter(
            Job.is_active.is_(True),
            or_(
                Job.deadline.is_(None),
                Job.deadline >= date.today(),
            ),
        )
        .order_by(Job.created_at.desc())
        .limit(5)
        .all()
    )

    pending_offers = [
        application.job_offer
        for application in applications
        if (
            application.job_offer
            and application.job_offer.status == "Pending"
        )
    ]

    return render_template(
        "candidate/dashboard.html",
        applications=applications,
        total_applications=total_applications,
        shortlisted=shortlisted,
        selected=selected,
        rejected=rejected,
        upcoming_interviews=upcoming_interviews,
        recent_jobs=recent_jobs,
        pending_offers=pending_offers,
        today=date.today(),
    )


# =========================================
# 2. BROWSE AND SEARCH JOBS
# =========================================

@candidate.route("/jobs")
@role_required("candidate")
def jobs():

    search = request.args.get("search", "").strip()
    location = request.args.get("location", "").strip()

    query = Job.query.filter(
        Job.is_active.is_(True),
        or_(
            Job.deadline.is_(None),
            Job.deadline >= date.today(),
        ),
    )

    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                Job.title.ilike(search_term),
                Job.company.ilike(search_term),
                Job.skills.ilike(search_term),
            )
        )

    if location:
        query = query.filter(
            Job.location.ilike(f"%{location}%")
        )

    job_list = query.order_by(Job.created_at.desc()).all()

    applied_ids = {
        application.job_id
        for application in Application.query.filter_by(
            candidate_id=current_user.id
        ).all()
    }

    return render_template(
        "candidate/jobs.html",
        jobs=job_list,
        applied_ids=applied_ids,
        search=search,
        location=location,
    )


# =========================================
# 3. JOB DETAILS
# =========================================

@candidate.route("/job/<int:job_id>")
@role_required("candidate")
def job_details(job_id):

    job = Job.query.filter_by(
        id=job_id,
        is_active=True,
    ).first_or_404()

    application = Application.query.filter_by(
        candidate_id=current_user.id,
        job_id=job.id,
    ).first()

    return render_template(
        "candidate/job_details.html",
        job=job,
        application=application,
        today=date.today(),
    )


# =========================================
# 4. APPLY FOR JOB
# =========================================

@candidate.route(
    "/apply/<int:job_id>",
    methods=["GET", "POST"],
)
@role_required("candidate")
def apply(job_id):

    job = Job.query.filter_by(
        id=job_id,
        is_active=True,
    ).first_or_404()

    existing = Application.query.filter_by(
        candidate_id=current_user.id,
        job_id=job.id,
    ).first()

    if existing:
        flash(
            "You have already applied for this job.",
            "warning",
        )
        return redirect(
            url_for("candidate.job_details", job_id=job.id)
        )

    if job.deadline and job.deadline < date.today():
        flash(
            "The application deadline has passed.",
            "warning",
        )
        return redirect(url_for("candidate.jobs"))

    total, filled, remaining = get_job_vacancy_counts(job)

    if remaining <= 0:
        flash(
            "Sorry, all vacancies for this job have been filled.",
            "warning",
        )
        return redirect(url_for("candidate.jobs"))

    if request.method == "POST":

        file = request.files.get("resume")
        is_valid, error_message = validate_resume(file)

        if not is_valid:
            flash(error_message, "danger")
            return render_template(
                "candidate/job_details.html",
                job=job,
                application=None,
                today=date.today(),
            )

        upload_folder = get_upload_folder()
        filename = generate_resume_filename()
        file_path = os.path.join(upload_folder, filename)

        try:
            file.save(file_path)

            application = Application(
                candidate_id=current_user.id,
                job_id=job.id,
                resume=filename,
                status="Applied",
            )

            db.session.add(application)
            db.session.flush()

            create_notification(
                current_user.id,
                f"Your application for {job.title} "
                "was submitted successfully.",
            )

            db.session.commit()

            flash(
                "Your application has been submitted successfully.",
                "success",
            )

            return redirect(
                url_for("candidate.applications")
            )

        except Exception:
            db.session.rollback()

            if os.path.isfile(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    current_app.logger.exception(
                        "Unable to remove failed resume upload"
                    )

            current_app.logger.exception(
                "Application submission failed"
            )

            flash(
                "Unable to submit your application. Please try again.",
                "danger",
            )

    return render_template(
        "candidate/job_details.html",
        job=job,
        application=None,
        today=date.today(),
    )


# =========================================
# 5. VIEW MY APPLICATIONS
# =========================================

@candidate.route("/applications")
@role_required("candidate")
def applications():

    application_list = (
        Application.query
        .filter_by(candidate_id=current_user.id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    expire_candidate_offers(application_list)

    return render_template(
        "candidate/applications.html",
        applications=application_list,
        today=date.today(),
    )


# =========================================
# 6. DOWNLOAD CANDIDATE RESUME
# =========================================

@candidate.route("/resume/<int:application_id>")
@role_required("candidate")
def download_resume(application_id):

    application = get_candidate_application(application_id)

    if not application.resume:
        flash("Resume file not found.", "danger")
        return redirect(url_for("candidate.applications"))

    filename = os.path.basename(application.resume)
    upload_folder = get_upload_folder()
    resume_path = os.path.join(upload_folder, filename)

    if not os.path.isfile(resume_path):
        flash("Resume file not found.", "danger")
        return redirect(url_for("candidate.applications"))

    return send_from_directory(
        upload_folder,
        filename,
        as_attachment=True,
        download_name="Resume.pdf",
    )


# =========================================
# 7. REPLACE RESUME
# =========================================

@candidate.route(
    "/upload-resume",
    methods=["POST"],
)
@role_required("candidate")
def upload_resume():

    application_id = request.form.get(
        "application_id",
        type=int,
    )

    if not application_id:
        flash("Invalid application.", "danger")
        return redirect(url_for("candidate.applications"))

    application = get_candidate_application(application_id)

    if application.status not in ["Applied", "Under Review"]:
        flash(
            "Resume cannot be changed at this application stage.",
            "warning",
        )
        return redirect(url_for("candidate.applications"))

    file = request.files.get("resume")
    is_valid, error_message = validate_resume(file)

    if not is_valid:
        flash(error_message, "danger")
        return redirect(url_for("candidate.applications"))

    upload_folder = get_upload_folder()
    filename = generate_resume_filename()
    file_path = os.path.join(upload_folder, filename)

    old_resume = application.resume

    try:
        file.save(file_path)
        application.resume = filename

        db.session.commit()

        old_filename = (
            os.path.basename(old_resume)
            if old_resume
            else None
        )

        if old_filename and old_filename != filename:
            old_path = os.path.join(upload_folder, old_filename)

            if os.path.isfile(old_path):
                try:
                    os.remove(old_path)
                except OSError:
                    current_app.logger.exception(
                        "Unable to remove old resume file"
                    )

        flash("Resume updated successfully.", "success")

    except Exception:
        db.session.rollback()

        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                current_app.logger.exception(
                    "Unable to remove failed replacement resume"
                )

        current_app.logger.exception(
            "Resume replacement failed"
        )

        flash(
            "Unable to update resume. Please try again.",
            "danger",
        )

    return redirect(url_for("candidate.applications"))


# =========================================
# 8. VIEW MY INTERVIEWS AND ROUNDS
# =========================================

@candidate.route("/interviews")
@role_required("candidate")
def interviews():

    interview_list = (
        Interview.query
        .join(Application)
        .filter(Application.candidate_id == current_user.id)
        .order_by(
            Interview.interview_date.desc(),
            Interview.round_number.asc(),
        )
        .all()
    )

    return render_template(
        "candidate/interviews.html",
        interviews=interview_list,
    )


# =========================================
# 9. DOWNLOAD OFFER LETTER
# =========================================

@candidate.route("/offer/download/<int:offer_id>")
@role_required("candidate")
def download_offer(offer_id):

    offer = get_candidate_offer(offer_id)

    if not offer.offer_letter:
        flash(
            "Offer letter is not available.",
            "warning",
        )
        return redirect(url_for("candidate.applications"))

    filename = os.path.basename(offer.offer_letter)

    offer_folder = current_app.config.get(
        "OFFER_UPLOAD_FOLDER"
    )

    if not offer_folder:
        flash(
            "Offer letter storage is not configured.",
            "danger",
        )
        return redirect(url_for("candidate.applications"))

    file_path = os.path.join(offer_folder, filename)

    if not os.path.isfile(file_path):
        flash(
            "Offer letter file could not be found.",
            "danger",
        )
        return redirect(url_for("candidate.applications"))

    return send_from_directory(
        offer_folder,
        filename,
        as_attachment=True,
        download_name="Offer_Letter.pdf",
    )


# =========================================
# 10. RESPOND TO JOB OFFER
# =========================================

@candidate.route(
    "/offer/respond/<int:offer_id>",
    methods=["POST"],
)
@role_required("candidate")
def respond_to_offer(offer_id):

    offer = get_candidate_offer(offer_id)
    application = offer.application

    decision = request.form.get(
        "decision",
        "",
    ).strip().lower()

    if decision not in ("accepted", "rejected"):
        current_app.logger.warning(
            "Invalid offer response. Offer ID: %s",
            offer_id,
        )

        flash(
            "Invalid offer response. Please try again.",
            "danger",
        )
        return redirect(url_for("candidate.applications"))

    decision = decision.capitalize()

    if offer.status != "Pending":
        flash(
            "This offer has already been processed.",
            "warning",
        )
        return redirect(url_for("candidate.applications"))

    if offer.expiry_date and offer.expiry_date < date.today():

        try:
            offer.status = "Expired"

            if application.status == "Offer Released":
                application.status = "Selected"

            create_notification(
                current_user.id,
                f"Your job offer for {application.job.title} has expired.",
            )

            create_notification(
                application.job.recruiter_id,
                f"The offer for {application.job.title} sent to "
                f"{current_user.name} has expired.",
            )

            db.session.commit()

            flash(
                "This offer has expired. You can no longer respond.",
                "warning",
            )

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Offer expiry update failed"
            )

            flash(
                "Unable to update the expired offer.",
                "danger",
            )

        return redirect(url_for("candidate.applications"))

    if decision == "Accepted":
        total, filled, remaining = get_job_vacancy_counts(
            application.job
        )

        if remaining <= 0:
            flash(
                "Sorry, this job's vacancies have already been filled. "
                "Please contact the recruiter.",
                "warning",
            )
            return redirect(url_for("candidate.applications"))

    try:
        offer.status = decision
        offer.responded_at = datetime.now()

        if decision == "Accepted":

            application.status = "Hired"

            create_notification(
                application.job.recruiter_id,
                f"{current_user.name} accepted the job offer "
                f"for {application.job.title}.",
            )

            create_notification(
                current_user.id,
                f"You have successfully accepted the offer "
                f"for {application.job.title}.",
            )

            success_message = (
                "Congratulations! You have accepted the job offer."
            )
            message_category = "success"

        else:

            application.status = "Selected"

            create_notification(
                application.job.recruiter_id,
                f"{current_user.name} rejected the job offer "
                f"for {application.job.title}.",
            )

            create_notification(
                current_user.id,
                f"You have rejected the offer "
                f"for {application.job.title}.",
            )

            success_message = "You have rejected the job offer."
            message_category = "info"

        db.session.commit()

        flash(
            success_message,
            message_category,
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Candidate offer response failed. Offer ID: %s",
            offer_id,
        )

        flash(
            "Unable to process your offer response. Please try again.",
            "danger",
        )

    return redirect(url_for("candidate.applications"))


# =========================================
# 11. CANDIDATE PROFILE
# =========================================

@candidate.route(
    "/profile",
    methods=["GET", "POST"],
)
@role_required("candidate")
def profile():

    if request.method == "POST":

        name = request.form.get(
            "name",
            "",
        ).strip()

        phone = request.form.get(
            "phone",
            "",
        ).strip()

        if not name:
            flash("Name is required.", "danger")

        elif len(name) > 100:
            flash(
                "Name cannot exceed 100 characters.",
                "danger",
            )

        elif len(phone) > 20:
            flash(
                "Phone number cannot exceed 20 characters.",
                "danger",
            )

        else:
            try:
                current_user.name = name
                current_user.phone = phone

                db.session.commit()

                flash(
                    "Profile updated successfully.",
                    "success",
                )

                return redirect(
                    url_for("candidate.profile")
                )

            except Exception:
                db.session.rollback()

                current_app.logger.exception(
                    "Candidate profile update failed"
                )

                flash(
                    "Unable to update profile.",
                    "danger",
                )

    return render_template("candidate/profile.html")
