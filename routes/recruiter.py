
import os
import uuid
from datetime import date, datetime

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user

from models import (
    db,
    User,
    Job,
    JobInterviewRound,
    Application,
    Interview,
    Feedback,
    JobOffer,
    Notification,
)
from routes.auth import role_required


recruiter = Blueprint(
    "recruiter",
    __name__,
    url_prefix="/recruiter",
)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def get_recruiter_application(application_id):
    return (
        Application.query
        .join(Job)
        .filter(
            Application.id == application_id,
            Job.recruiter_id == current_user.id,
        )
        .first_or_404()
    )


def get_recruiter_interview(interview_id):
    return (
        Interview.query
        .join(Application)
        .join(Job)
        .filter(
            Interview.id == interview_id,
            Job.recruiter_id == current_user.id,
        )
        .first_or_404()
    )


def get_recruiter_offer(offer_id):
    return (
        JobOffer.query
        .join(Application)
        .join(Job)
        .filter(
            JobOffer.id == offer_id,
            Job.recruiter_id == current_user.id,
        )
        .first_or_404()
    )


def notify_candidate(user_id, message):
    db.session.add(
        Notification(
            user_id=user_id,
            message=message,
        )
    )


def get_configured_rounds(job_id):
    return (
        JobInterviewRound.query
        .filter_by(job_id=job_id)
        .order_by(JobInterviewRound.round_number.asc())
        .all()
    )


def get_next_round_number(application_id):
    interviews = (
        Interview.query
        .filter_by(application_id=application_id)
        .order_by(Interview.round_number.asc())
        .all()
    )

    used_rounds = {
        item.round_number
        for item in interviews
        if item.status != "Cancelled"
    }

    number = 1

    while number in used_rounds:
        number += 1

    return number


def get_upload_folder():
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


def get_offer_upload_folder():
    folder = current_app.config["OFFER_UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


def save_job_rounds(job, form):
    try:
        round_count = int(form.get("round_count", "0"))
    except (ValueError, TypeError):
        raise ValueError("Enter a valid number of interview rounds.")

    if round_count < 0 or round_count > 10:
        raise ValueError("Interview rounds must be between 0 and 10.")

    round_data = []

    for number in range(1, round_count + 1):
        name = form.get(
            f"round_name_{number}", ""
        ).strip()

        description = form.get(
            f"round_description_{number}", ""
        ).strip()

        if not name:
            raise ValueError(
                f"Please enter the name for Round {number}."
            )

        round_data.append({
            "round_number": number,
            "round_name": name,
            "description": description,
        })

    applications = Application.query.filter_by(
        job_id=job.id
    ).all()

    has_interviews = any(
        application.interviews
        for application in applications
    )

    if has_interviews:
        existing = get_configured_rounds(job.id)

        old_data = [
            (
                item.round_number,
                item.round_name,
                item.description or "",
            )
            for item in existing
        ]

        new_data = [
            (
                item["round_number"],
                item["round_name"],
                item["description"],
            )
            for item in round_data
        ]

        if old_data != new_data:
            raise ValueError(
                "Interview rounds cannot be changed after interviews have started."
            )

        return

    JobInterviewRound.query.filter_by(
        job_id=job.id
    ).delete(synchronize_session=False)

    for item in round_data:
        db.session.add(
            JobInterviewRound(
                job_id=job.id,
                round_number=item["round_number"],
                round_name=item["round_name"],
                description=item["description"],
            )
        )


def redirect_to_application(application):
    return redirect(
        url_for(
            "recruiter.application_details",
            application_id=application.id,
        )
    )


def validate_pdf_upload(file, label):
    if not file or not file.filename:
        raise ValueError(f"Please select a {label} PDF file.")

    if not file.filename.lower().endswith(".pdf"):
        raise ValueError(f"Only PDF {label} files are allowed.")

    max_size = current_app.config.get(
        "MAX_CONTENT_LENGTH",
        5 * 1024 * 1024,
    )

    try:
        file.stream.seek(0, os.SEEK_END)
        file_size = file.stream.tell()
        file.stream.seek(0)

        if file_size == 0:
            raise ValueError(f"{label.capitalize()} PDF is empty.")

        if file_size > max_size:
            raise ValueError(
                f"{label.capitalize()} PDF must be smaller than 5 MB."
            )

        signature = file.stream.read(5)
        file.stream.seek(0)

        if signature != b"%PDF-":
            raise ValueError(f"Invalid {label} PDF file.")

    except (OSError, AttributeError):
        raise ValueError(f"Unable to read the {label} PDF file.")

    return True


def save_offer_pdf(file):
    if not file or not file.filename:
        return None

    validate_pdf_upload(file, "offer letter")

    folder = get_offer_upload_folder()
    filename = f"offer_{uuid.uuid4().hex}.pdf"
    file_path = os.path.join(folder, filename)

    file.save(file_path)

    return filename


def remove_offer_file(filename):
    if not filename:
        return

    folder = current_app.config.get("OFFER_UPLOAD_FOLDER")

    if not folder:
        return

    safe_filename = os.path.basename(filename)
    path = os.path.join(folder, safe_filename)

    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            current_app.logger.exception(
                "Unable to remove offer file: %s",
                safe_filename,
            )


def remove_resume_file(filename):
    if not filename:
        return

    folder = current_app.config.get("UPLOAD_FOLDER")

    if not folder:
        return

    safe_filename = os.path.basename(filename)
    path = os.path.join(folder, safe_filename)

    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            current_app.logger.exception(
                "Unable to remove resume file: %s",
                safe_filename,
            )


# =====================================================
# 1. RECRUITER DASHBOARD
# =====================================================

@recruiter.route("/dashboard")
@role_required("recruiter")
def dashboard():

    jobs = (
        Job.query
        .filter_by(recruiter_id=current_user.id)
        .order_by(Job.created_at.desc())
        .all()
    )

    job_ids = [job.id for job in jobs]

    if job_ids:
        applications = (
            Application.query
            .filter(Application.job_id.in_(job_ids))
            .order_by(Application.applied_at.desc())
            .all()
        )

        total_interviews = (
            Interview.query
            .join(Application)
            .filter(Application.job_id.in_(job_ids))
            .count()
        )

        total_offers = (
            JobOffer.query
            .join(Application)
            .filter(Application.job_id.in_(job_ids))
            .count()
        )

        accepted_offers = (
            JobOffer.query
            .join(Application)
            .filter(
                Application.job_id.in_(job_ids),
                JobOffer.status == "Accepted",
            )
            .count()
        )

        hired_candidates = Application.query.filter(
            Application.job_id.in_(job_ids),
            Application.status == "Hired",
        ).count()

    else:
        applications = []
        total_interviews = 0
        total_offers = 0
        accepted_offers = 0
        hired_candidates = 0

    total_jobs = len(jobs)
    total_applications = len(applications)

    total_vacancies = sum(
        job.vacancies or 1 for job in jobs
    )

    filled_vacancies = sum(
        application.status in ["Selected", "Hired"]
        for application in applications
    )

    remaining_vacancies = max(
        total_vacancies - filled_vacancies,
        0,
    )

    shortlisted = sum(
        application.status == "Shortlisted"
        for application in applications
    )

    return render_template(
        "recruiter/dashboard.html",
        jobs=jobs,
        applications=applications[:5],
        total_jobs=total_jobs,
        total_applications=total_applications,
        shortlisted=shortlisted,
        total_interviews=total_interviews,
        total_vacancies=total_vacancies,
        filled_vacancies=filled_vacancies,
        remaining_vacancies=remaining_vacancies,
        total_offers=total_offers,
        accepted_offers=accepted_offers,
        hired_candidates=hired_candidates,
    )


# =====================================================
# 2. VIEW JOBS
# =====================================================

@recruiter.route("/jobs")
@role_required("recruiter")
def jobs():

    job_list = (
        Job.query
        .filter_by(recruiter_id=current_user.id)
        .order_by(Job.created_at.desc())
        .all()
    )

    return render_template(
        "recruiter/jobs.html",
        jobs=job_list,
    )


# =====================================================
# 3. ADD JOB
# =====================================================

@recruiter.route("/jobs/add", methods=["GET", "POST"])
@role_required("recruiter")
def add_job():

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        location = request.form.get("location", "").strip()
        job_type = request.form.get("job_type", "").strip()
        salary = request.form.get("salary", "").strip()
        description = request.form.get("description", "").strip()
        skills = request.form.get("skills", "").strip()

        vacancies_text = request.form.get(
            "vacancies", "1"
        ).strip()

        deadline_text = request.form.get(
            "deadline", ""
        ).strip()

        if not all([title, company, description]):
            flash(
                "Title, company and description are required.",
                "danger",
            )
            return render_template(
                "recruiter/add_job.html",
                today=date.today().isoformat(),
            )

        try:
            vacancies = int(vacancies_text)

            if vacancies < 1:
                raise ValueError

        except (ValueError, TypeError):
            flash(
                "Number of vacancies must be greater than 0.",
                "danger",
            )
            return render_template(
                "recruiter/add_job.html",
                today=date.today().isoformat(),
            )

        deadline = None

        if deadline_text:
            try:
                deadline = datetime.strptime(
                    deadline_text,
                    "%Y-%m-%d",
                ).date()

                if deadline < date.today():
                    raise ValueError(
                        "Application deadline cannot be in the past."
                    )

            except ValueError as error:
                flash(str(error), "danger")
                return render_template(
                    "recruiter/add_job.html",
                    today=date.today().isoformat(),
                )

        job = Job(
            recruiter_id=current_user.id,
            title=title,
            company=company,
            location=location,
            job_type=job_type,
            salary=salary,
            vacancies=vacancies,
            description=description,
            skills=skills,
            deadline=deadline,
            is_active=True,
        )

        try:
            db.session.add(job)
            db.session.flush()

            save_job_rounds(job, request.form)

            db.session.commit()

            flash(
                "Job and interview process posted successfully.",
                "success",
            )
            return redirect(url_for("recruiter.jobs"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "Error while creating job"
            )
            flash(
                "Unable to post job. Please try again.",
                "danger",
            )

    return render_template(
        "recruiter/add_job.html",
        today=date.today().isoformat(),
    )


# =====================================================
# 4. EDIT JOB
# =====================================================

@recruiter.route(
    "/jobs/edit/<int:job_id>",
    methods=["GET", "POST"],
)
@role_required("recruiter")
def edit_job(job_id):

    job = Job.query.filter_by(
        id=job_id,
        recruiter_id=current_user.id,
    ).first_or_404()

    configured_rounds = get_configured_rounds(job.id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        location = request.form.get("location", "").strip()
        job_type = request.form.get("job_type", "").strip()
        salary = request.form.get("salary", "").strip()
        description = request.form.get("description", "").strip()
        skills = request.form.get("skills", "").strip()

        vacancies_text = request.form.get(
            "vacancies",
            str(job.vacancies or 1),
        ).strip()

        deadline_text = request.form.get(
            "deadline", ""
        ).strip()

        if not all([title, company, description]):
            flash(
                "Title, company and description are required.",
                "danger",
            )
            return render_template(
                "recruiter/edit_job.html",
                job=job,
                configured_rounds=configured_rounds,
            )

        try:
            vacancies = int(vacancies_text)

            if vacancies < 1:
                raise ValueError(
                    "Number of vacancies must be greater than 0."
                )

            deadline = (
                datetime.strptime(
                    deadline_text,
                    "%Y-%m-%d",
                ).date()
                if deadline_text else None
            )

            if deadline and deadline < date.today():
                raise ValueError(
                    "Application deadline cannot be in the past."
                )

            job.title = title
            job.company = company
            job.location = location
            job.job_type = job_type
            job.salary = salary
            job.vacancies = vacancies
            job.description = description
            job.skills = skills
            job.deadline = deadline
            job.is_active = (
                request.form.get("is_active") == "true"
            )

            save_job_rounds(job, request.form)

            db.session.commit()

            flash("Job updated successfully.", "success")
            return redirect(url_for("recruiter.jobs"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "Error while updating job"
            )
            flash(
                "Unable to update job.",
                "danger",
            )

    return render_template(
        "recruiter/edit_job.html",
        job=job,
        configured_rounds=configured_rounds,
    )


# =====================================================
# 5. DELETE JOB
# =====================================================

@recruiter.route(
    "/jobs/delete/<int:job_id>",
    methods=["POST"],
)
@role_required("recruiter")
def delete_job(job_id):

    job = Job.query.filter_by(
        id=job_id,
        recruiter_id=current_user.id,
    ).first_or_404()

    offer_files_to_delete = []
    resume_files_to_delete = []

    try:
        applications = Application.query.filter_by(
            job_id=job.id
        ).all()

        for application in applications:
            if application.resume:
                resume_files_to_delete.append(application.resume)

            offer = application.job_offer

            if offer and offer.offer_letter:
                offer_files_to_delete.append(offer.offer_letter)

            for interview in application.interviews:
                Feedback.query.filter_by(
                    interview_id=interview.id
                ).delete(synchronize_session=False)

            Interview.query.filter_by(
                application_id=application.id
            ).delete(synchronize_session=False)

            JobOffer.query.filter_by(
                application_id=application.id
            ).delete(synchronize_session=False)

        Application.query.filter_by(
            job_id=job.id
        ).delete(synchronize_session=False)

        JobInterviewRound.query.filter_by(
            job_id=job.id
        ).delete(synchronize_session=False)

        db.session.delete(job)
        db.session.commit()

        # Delete physical files only after successful database commit.
        for filename in offer_files_to_delete:
            remove_offer_file(filename)

        for filename in resume_files_to_delete:
            remove_resume_file(filename)

        flash(
            "Job and its related records deleted successfully.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error while deleting job"
        )
        flash(
            "Unable to delete job.",
            "danger",
        )

    return redirect(url_for("recruiter.jobs"))


# =====================================================
# 6. VIEW APPLICATIONS
# =====================================================

@recruiter.route("/applications")
@role_required("recruiter")
def applications():

    job_ids = [
        job.id
        for job in Job.query.filter_by(
            recruiter_id=current_user.id
        ).all()
    ]

    if job_ids:
        application_list = (
            Application.query
            .filter(Application.job_id.in_(job_ids))
            .order_by(Application.applied_at.desc())
            .all()
        )
    else:
        application_list = []

    return render_template(
        "recruiter/applications.html",
        applications=application_list,
    )


# =====================================================
# 7. APPLICATION DETAILS
# =====================================================

@recruiter.route("/application/<int:application_id>")
@role_required("recruiter")
def application_details(application_id):

    application = get_recruiter_application(application_id)

    candidate_user = db.session.get(
        User,
        application.candidate_id,
    )

    configured_rounds = get_configured_rounds(
        application.job_id
    )

    return render_template(
        "recruiter/application_details.html",
        application=application,
        candidate=candidate_user,
        configured_rounds=configured_rounds,
    )


# =====================================================
# 8. UPDATE SCREENING DECISION
# =====================================================

@recruiter.route(
    "/application/decision/<int:application_id>",
    methods=["POST"],
)
@role_required("recruiter")
def update_application_status(application_id):

    application = get_recruiter_application(application_id)

    decision = request.form.get(
        "decision", ""
    ).strip()

    allowed_decisions = [
        "Under Review",
        "Shortlisted",
        "Not Shortlisted",
        "Rejected",
    ]

    if decision not in allowed_decisions:
        flash("Invalid recruitment decision.", "danger")
        return redirect_to_application(application)

    if application.status in [
        "Selected",
        "Offer Released",
        "Hired",
        "Rejected",
        "Not Shortlisted",
    ]:
        flash(
            "A final recruitment decision has already been made.",
            "warning",
        )
        return redirect_to_application(application)

    if application.interviews:
        flash(
            "Screening decisions cannot be changed after interviews begin.",
            "warning",
        )
        return redirect_to_application(application)

    try:
        application.status = decision

        notify_candidate(
            application.candidate_id,
            f"Your application for {application.job.title} "
            f"has been updated: {decision}.",
        )

        db.session.commit()

        flash(
            f"Candidate status updated to {decision}.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Application screening decision failed"
        )
        flash(
            "Unable to update candidate status.",
            "danger",
        )

    return redirect_to_application(application)


# =====================================================
# 9. SHORTLIST CANDIDATE
# =====================================================

@recruiter.route(
    "/shortlist/<int:application_id>",
    methods=["POST"],
)
@role_required("recruiter")
def shortlist(application_id):

    application = get_recruiter_application(application_id)

    if application.status not in ["Applied", "Under Review"]:
        flash(
            "This application cannot be shortlisted.",
            "warning",
        )
        return redirect_to_application(application)

    try:
        application.status = "Shortlisted"

        notify_candidate(
            application.candidate_id,
            f"You have been shortlisted for {application.job.title}.",
        )

        db.session.commit()

        flash(
            "Candidate shortlisted successfully.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error while shortlisting candidate"
        )
        flash(
            "Unable to shortlist candidate.",
            "danger",
        )

    return redirect_to_application(application)


# =====================================================
# 10. SCHEDULE INTERVIEW
# =====================================================

@recruiter.route(
    "/interview/schedule/<int:application_id>",
    methods=["GET", "POST"],
)
@role_required("recruiter")
def schedule_interview(application_id):

    application = get_recruiter_application(application_id)

    if application.status not in [
        "Shortlisted",
        "Interview In Progress",
    ]:
        flash(
            "This candidate is not eligible for interview scheduling.",
            "warning",
        )
        return redirect_to_application(application)

    scheduled_interview = Interview.query.filter_by(
        application_id=application.id,
        status="Scheduled",
    ).first()

    if scheduled_interview:
        flash(
            "An interview is already scheduled. Reschedule it instead.",
            "warning",
        )
        return redirect_to_application(application)

    configured_rounds = get_configured_rounds(application.job_id)

    all_interviews = (
        Interview.query
        .filter_by(application_id=application.id)
        .order_by(Interview.round_number.asc())
        .all()
    )

    job_round_id = None

    if configured_rounds:
        round_number = None

        for configured_round in configured_rounds:
            round_interviews = [
                item for item in all_interviews
                if (
                    item.round_number == configured_round.round_number
                    and item.status != "Cancelled"
                )
            ]

            if not round_interviews:
                round_number = configured_round.round_number
                job_round_id = configured_round.id
                break

            latest_interview = round_interviews[-1]

            if (
                latest_interview.status == "Completed"
                and latest_interview.feedback
                and latest_interview.feedback.decision == "Passed"
            ):
                continue

            flash(
                f"{configured_round.round_name} must be passed "
                "before scheduling the next round.",
                "warning",
            )
            return redirect_to_application(application)

        if round_number is None:
            flash(
                "All configured interview rounds have been completed.",
                "info",
            )
            return redirect_to_application(application)

    else:
        passed_numbers = {
            item.round_number
            for item in all_interviews
            if (
                item.status == "Completed"
                and item.feedback
                and item.feedback.decision == "Passed"
            )
        }

        round_number = 1

        while round_number in passed_numbers:
            round_number += 1

        if round_number > 10:
            flash(
                "Maximum interview rounds reached.",
                "warning",
            )
            return redirect_to_application(application)

        if round_number > 1:
            previous = next(
                (
                    item for item in all_interviews
                    if (
                        item.round_number == round_number - 1
                        and item.status == "Completed"
                        and item.feedback
                        and item.feedback.decision == "Passed"
                    )
                ),
                None,
            )

            if not previous:
                flash(
                    "Previous interview round must be passed first.",
                    "warning",
                )
                return redirect_to_application(application)

    round_label = f"Round {round_number}"
    round_name = ""

    if request.method == "POST":
        round_label = request.form.get(
            "round_label", ""
        ).strip()

        round_name = request.form.get(
            "round_name", ""
        ).strip()

        date_text = request.form.get(
            "interview_date", ""
        ).strip()

        mode = request.form.get(
            "mode", ""
        ).strip()

        link = request.form.get(
            "link", ""
        ).strip()

        allowed_round_types = [
            "Coding Round",
            "Technical Round",
            "Managerial Round",
            "HR Discussion",
            "Offer Discussion",
            "Others",
        ]

        try:
            if not round_label:
                raise ValueError(
                    "Please enter the interview round number or label."
                )

            if len(round_label) > 50:
                raise ValueError(
                    "Interview round label cannot exceed 50 characters."
                )

            if round_name not in allowed_round_types:
                raise ValueError(
                    "Please select a valid interview round type."
                )

            if not date_text or not mode:
                raise ValueError(
                    "Please fill all required interview details."
                )

            interview_datetime = datetime.strptime(
                date_text,
                "%Y-%m-%dT%H:%M",
            )

            if interview_datetime <= datetime.now():
                raise ValueError(
                    "Interview date and time must be in the future."
                )

            if mode not in ["Online", "Offline", "Phone"]:
                raise ValueError("Select a valid interview mode.")

            if len(link) > 255:
                raise ValueError(
                    "Meeting link or location cannot exceed 255 characters."
                )

            cancelled_interview = Interview.query.filter_by(
                application_id=application.id,
                round_number=round_number,
                status="Cancelled",
            ).first()

            if cancelled_interview:
                interview = cancelled_interview
                interview.job_round_id = job_round_id
                interview.round_label = round_label
                interview.round_name = round_name
                interview.interview_date = interview_datetime
                interview.interview_mode = mode
                interview.meeting_link = link
                interview.status = "Scheduled"
                interview.feedback = None

            else:
                interview = Interview(
                    application_id=application.id,
                    job_round_id=job_round_id,
                    round_number=round_number,
                    round_label=round_label,
                    round_name=round_name,
                    interview_date=interview_datetime,
                    interview_mode=mode,
                    meeting_link=link,
                    status="Scheduled",
                )
                db.session.add(interview)

            application.status = "Interview In Progress"

            notify_candidate(
                application.candidate_id,
                f"{round_label} - {round_name} "
                f"has been scheduled for {application.job.title}.",
            )

            db.session.commit()

            flash(
                f"{round_label} - {round_name} scheduled successfully.",
                "success",
            )
            return redirect_to_application(application)

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "Interview scheduling failed"
            )
            flash(
                "Unable to schedule interview.",
                "danger",
            )

    return render_template(
        "recruiter/schedule_interview.html",
        application=application,
        round_number=round_number,
        round_label=round_label,
        round_name=round_name,
        configured_rounds=configured_rounds,
    )


# =====================================================
# 11. RESCHEDULE INTERVIEW
# =====================================================

@recruiter.route(
    "/interview/reschedule/<int:interview_id>",
    methods=["GET", "POST"],
)
@role_required("recruiter")
def reschedule_interview(interview_id):

    interview = get_recruiter_interview(interview_id)
    application = interview.application

    if interview.status != "Scheduled":
        flash(
            "Only scheduled interviews can be rescheduled.",
            "warning",
        )
        return redirect_to_application(application)

    if request.method == "POST":
        date_text = request.form.get(
            "interview_date", ""
        ).strip()

        mode = request.form.get(
            "mode", ""
        ).strip()

        link = request.form.get(
            "link", ""
        ).strip()

        try:
            interview_date = datetime.strptime(
                date_text,
                "%Y-%m-%dT%H:%M",
            )

            if interview_date <= datetime.now():
                raise ValueError(
                    "Interview date must be in the future."
                )

            if mode not in ["Online", "Offline", "Phone"]:
                raise ValueError(
                    "Please select a valid interview mode."
                )

            if len(link) > 255:
                raise ValueError("Meeting link is too long.")

            interview.interview_date = interview_date
            interview.interview_mode = mode
            interview.meeting_link = link

            label = (
                interview.round_label
                or f"Round {interview.round_number}"
            )

            notify_candidate(
                application.candidate_id,
                f"Your {label} - {interview.round_name} "
                "has been rescheduled.",
            )

            db.session.commit()

            flash(
                "Interview rescheduled successfully.",
                "success",
            )
            return redirect_to_application(application)

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "Interview rescheduling failed"
            )
            flash(
                "Unable to reschedule interview.",
                "danger",
            )

    return render_template(
        "recruiter/schedule_interview.html",
        application=application,
        interview=interview,
        round_number=interview.round_number,
        round_label=interview.round_label,
        round_name=interview.round_name,
    )


# =====================================================
# 12. CANCEL INTERVIEW
# =====================================================

@recruiter.route(
    "/interview/cancel/<int:interview_id>",
    methods=["POST"],
)
@role_required("recruiter")
def cancel_interview(interview_id):

    interview = get_recruiter_interview(interview_id)
    application = interview.application

    if interview.status != "Scheduled":
        flash(
            "Only scheduled interviews can be cancelled.",
            "warning",
        )
        return redirect_to_application(application)

    try:
        interview.status = "Cancelled"

        if interview.round_number == 1:
            application.status = "Shortlisted"
        else:
            application.status = "Interview In Progress"

        label = (
            interview.round_label
            or f"Round {interview.round_number}"
        )

        notify_candidate(
            application.candidate_id,
            f"Your {label} - {interview.round_name} has been cancelled.",
        )

        db.session.commit()

        flash(
            "Interview cancelled successfully.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Interview cancellation failed"
        )
        flash(
            "Unable to cancel interview.",
            "danger",
        )

    return redirect_to_application(application)


# =====================================================
# 13. COMPLETE INTERVIEW
# =====================================================

@recruiter.route(
    "/interview/complete/<int:interview_id>",
    methods=["POST"],
)
@role_required("recruiter")
def complete_interview(interview_id):

    interview = get_recruiter_interview(interview_id)

    if interview.status != "Scheduled":
        flash(
            "This interview cannot be marked completed.",
            "warning",
        )
        return redirect_to_application(interview.application)

    if interview.interview_date > datetime.now():
        flash(
            "The scheduled interview time has not arrived yet.",
            "warning",
        )
        return redirect_to_application(interview.application)

    try:
        interview.status = "Completed"
        db.session.commit()

        flash(
            "Interview marked as completed. Submit feedback for this round.",
            "success",
        )

        return redirect(
            url_for(
                "recruiter.feedback",
                interview_id=interview.id,
            )
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error while completing interview"
        )
        flash(
            "Unable to update interview status.",
            "danger",
        )
        return redirect_to_application(interview.application)


# =====================================================
# 14. INTERVIEW FEEDBACK
# =====================================================

@recruiter.route(
    "/feedback/<int:interview_id>",
    methods=["GET", "POST"],
)
@role_required("recruiter")
def feedback(interview_id):

    interview = get_recruiter_interview(interview_id)
    existing_feedback = interview.feedback

    if request.method == "POST":
        if interview.status != "Completed":
            flash(
                "Complete the interview before submitting feedback.",
                "warning",
            )
            return redirect_to_application(interview.application)

        if existing_feedback:
            flash(
                "Feedback has already been submitted for this round.",
                "warning",
            )
            return redirect_to_application(interview.application)

        try:
            rating = int(request.form.get("rating", "0"))
        except (ValueError, TypeError):
            rating = 0

        comments = request.form.get(
            "comments", ""
        ).strip()

        decision = request.form.get(
            "decision", ""
        ).strip()

        if rating < 1 or rating > 5:
            flash(
                "Rating must be between 1 and 5.",
                "danger",
            )

        elif decision not in ["Passed", "Failed", "On Hold"]:
            flash(
                "Please select Passed, Failed or On Hold.",
                "danger",
            )

        elif not comments:
            flash(
                "Please provide interview comments.",
                "danger",
            )

        else:
            try:
                new_feedback = Feedback(
                    interview_id=interview.id,
                    rating=rating,
                    comments=comments,
                    decision=decision,
                )

                db.session.add(new_feedback)

                application = interview.application

                if decision == "Passed":
                    application.status = "Interview In Progress"

                elif decision == "Failed":
                    application.status = "Rejected"

                else:
                    application.status = "On Hold"

                label = (
                    interview.round_label
                    or f"Round {interview.round_number}"
                )

                notify_candidate(
                    application.candidate_id,
                    f"Your {label} - {interview.round_name} result "
                    f"for {application.job.title}: {decision}.",
                )

                db.session.commit()

                flash(
                    "Interview round feedback saved successfully.",
                    "success",
                )
                return redirect_to_application(application)

            except Exception:
                db.session.rollback()
                current_app.logger.exception(
                    "Error while saving interview feedback"
                )
                flash(
                    "Unable to save interview feedback.",
                    "danger",
                )

    return render_template(
        "recruiter/feedback.html",
        interview=interview,
        feedback=existing_feedback,
    )


# =====================================================
# 15. FINAL SELECTION / REJECTION
# =====================================================

@recruiter.route(
    "/application/final-decision/<int:application_id>",
    methods=["POST"],
)
@role_required("recruiter")
def final_decision(application_id):

    application = get_recruiter_application(application_id)

    decision = request.form.get(
        "decision", ""
    ).strip()

    if decision not in ["Selected", "Rejected"]:
        flash(
            "Please select a valid final decision.",
            "danger",
        )
        return redirect_to_application(application)

    if application.status in [
        "Selected",
        "Offer Released",
        "Hired",
        "Rejected",
        "Not Shortlisted",
    ]:
        flash(
            "A final decision has already been made.",
            "warning",
        )
        return redirect_to_application(application)

    if decision == "Selected":
        configured_rounds = get_configured_rounds(
            application.job_id
        )

        interviews = (
            Interview.query
            .filter_by(application_id=application.id)
            .order_by(Interview.round_number.asc())
            .all()
        )

        active_interviews = [
            item for item in interviews
            if item.status != "Cancelled"
        ]

        if configured_rounds:
            expected_numbers = [
                item.round_number for item in configured_rounds
            ]

            actual_numbers = [
                item.round_number for item in active_interviews
            ]

            if actual_numbers != expected_numbers:
                flash(
                    "Complete all configured interview rounds in sequence before final selection.",
                    "warning",
                )
                return redirect_to_application(application)

        if not active_interviews:
            flash(
                "At least one interview round is required before selection.",
                "warning",
            )
            return redirect_to_application(application)

        for interview in active_interviews:
            if (
                interview.status != "Completed"
                or not interview.feedback
                or interview.feedback.decision != "Passed"
            ):
                flash(
                    "The candidate must pass every interview round before final selection.",
                    "warning",
                )
                return redirect_to_application(application)

        filled_vacancies = Application.query.filter(
            Application.job_id == application.job_id,
            Application.status.in_(["Selected", "Hired"]),
            Application.id != application.id,
        ).count()

        if filled_vacancies >= (application.job.vacancies or 1):
            flash(
                "All vacancies for this job have already been filled.",
                "warning",
            )
            return redirect_to_application(application)

    try:
        application.status = decision

        notify_candidate(
            application.candidate_id,
            f"Final recruitment decision for "
            f"{application.job.title}: {decision}.",
        )

        db.session.commit()

        flash(
            f"Candidate marked as {decision}.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Final recruitment decision failed"
        )
        flash(
            "Unable to update final decision.",
            "danger",
        )

    return redirect_to_application(application)


# =====================================================
# 16. CREATE / RELEASE JOB OFFER
# =====================================================

@recruiter.route(
    "/offer/create/<int:application_id>",
    methods=["GET", "POST"],
)
@role_required("recruiter")
def create_offer(application_id):

    application = get_recruiter_application(application_id)

    if application.status not in ["Selected", "Offer Released"]:
        flash(
            "Only selected candidates can receive job offers.",
            "warning",
        )
        return redirect_to_application(application)

    existing_offer = JobOffer.query.filter_by(
        application_id=application.id
    ).first()

    if existing_offer and existing_offer.status in [
        "Pending",
        "Accepted",
    ]:
        flash(
            "An active or accepted offer already exists for this candidate.",
            "warning",
        )
        return redirect(
            url_for(
                "recruiter.offer_details",
                offer_id=existing_offer.id,
            )
        )

    if request.method == "POST":
        designation = request.form.get(
            "designation", ""
        ).strip()

        salary_text = request.form.get(
            "offered_salary", ""
        ).strip()

        joining_text = request.form.get(
            "joining_date", ""
        ).strip()

        expiry_text = request.form.get(
            "expiry_date", ""
        ).strip()

        additional_terms = request.form.get(
            "additional_terms", ""
        ).strip()

        uploaded_file = request.files.get("offer_letter")
        saved_filename = None
        old_filename = None

        try:
            if not designation:
                raise ValueError("Designation is required.")

            if not salary_text:
                raise ValueError("Offered salary is required.")

            try:
                salary_value = float(
                    salary_text.replace(",", "").replace("₹", "").strip()
                )
            except ValueError:
                raise ValueError("Enter a valid offered salary.")

            if salary_value <= 0:
                raise ValueError(
                    "Offered salary must be greater than zero."
                )

            if not joining_text or not expiry_text:
                raise ValueError(
                    "Joining date and offer expiry date are required."
                )

            joining_date = datetime.strptime(
                joining_text,
                "%Y-%m-%d",
            ).date()

            expiry_date = datetime.strptime(
                expiry_text,
                "%Y-%m-%d",
            ).date()

            if joining_date < date.today():
                raise ValueError(
                    "Joining date cannot be in the past."
                )

            if expiry_date < date.today():
                raise ValueError(
                    "Offer expiry date cannot be in the past."
                )

            if expiry_date >= joining_date:
                raise ValueError(
                    "Offer expiry date must be before the joining date."
                )

            if uploaded_file and uploaded_file.filename:
                saved_filename = save_offer_pdf(uploaded_file)

            if existing_offer:
                old_filename = existing_offer.offer_letter

                existing_offer.designation = designation
                existing_offer.offered_salary = salary_text
                existing_offer.joining_date = joining_date
                existing_offer.expiry_date = expiry_date
                existing_offer.additional_terms = additional_terms

                if saved_filename:
                    existing_offer.offer_letter = saved_filename

                existing_offer.status = "Pending"
                existing_offer.responded_at = None

                offer = existing_offer

            else:
                offer = JobOffer(
                    application_id=application.id,
                    designation=designation,
                    offered_salary=salary_text,
                    joining_date=joining_date,
                    expiry_date=expiry_date,
                    additional_terms=additional_terms,
                    offer_letter=saved_filename,
                    status="Pending",
                )
                db.session.add(offer)

            application.status = "Offer Released"

            notify_candidate(
                application.candidate_id,
                f"A job offer has been released for "
                f"{application.job.title}. Please review your offer.",
            )

            db.session.commit()

            # Remove the old file only after the new offer is committed.
            if (
                saved_filename
                and old_filename
                and old_filename != saved_filename
            ):
                remove_offer_file(old_filename)

            flash(
                "Job offer released successfully.",
                "success",
            )

            return redirect(
                url_for(
                    "recruiter.offer_details",
                    offer_id=offer.id,
                )
            )

        except ValueError as error:
            db.session.rollback()

            if saved_filename:
                remove_offer_file(saved_filename)

            flash(str(error), "danger")

        except Exception:
            db.session.rollback()

            if saved_filename:
                remove_offer_file(saved_filename)

            current_app.logger.exception(
                "Job offer creation failed"
            )
            flash(
                "Unable to create job offer.",
                "danger",
            )

    return render_template(
        "recruiter/create_offer.html",
        application=application,
    )


# =====================================================
# 17. OFFER DETAILS
# =====================================================

@recruiter.route("/offer/<int:offer_id>")
@role_required("recruiter")
def offer_details(offer_id):

    offer = get_recruiter_offer(offer_id)

    return render_template(
        "recruiter/offer_details.html",
        offer=offer,
        application=offer.application,
    )


# =====================================================
# 18. DOWNLOAD OFFER LETTER
# =====================================================

@recruiter.route("/offer/download/<int:offer_id>")
@role_required("recruiter")
def download_offer(offer_id):

    offer = get_recruiter_offer(offer_id)

    if not offer.offer_letter:
        flash(
            "Offer letter is not available.",
            "warning",
        )
        return redirect(
            url_for(
                "recruiter.offer_details",
                offer_id=offer.id,
            )
        )

    folder = current_app.config.get("OFFER_UPLOAD_FOLDER")

    if not folder:
        flash(
            "Offer letter storage is not configured.",
            "danger",
        )
        return redirect(
            url_for(
                "recruiter.offer_details",
                offer_id=offer.id,
            )
        )

    filename = os.path.basename(offer.offer_letter)
    path = os.path.join(folder, filename)

    if not os.path.isfile(path):
        flash(
            "Offer letter file not found.",
            "danger",
        )
        return redirect(
            url_for(
                "recruiter.offer_details",
                offer_id=offer.id,
            )
        )

    return send_from_directory(
        folder,
        filename,
        as_attachment=True,
        download_name="Offer_Letter.pdf",
    )


# =====================================================
# 19. VIEW ALL OFFERS
# =====================================================

@recruiter.route("/offers")
@role_required("recruiter")
def offers():

    offer_list = (
        JobOffer.query
        .join(Application)
        .join(Job)
        .filter(Job.recruiter_id == current_user.id)
        .order_by(JobOffer.created_at.desc())
        .all()
    )

    return render_template(
        "recruiter/offers.html",
        offers=offer_list,
    )


# =====================================================
# 20. CANCEL OFFER
# =====================================================

@recruiter.route(
    "/offer/cancel/<int:offer_id>",
    methods=["POST"],
)
@role_required("recruiter")
def cancel_offer(offer_id):

    offer = get_recruiter_offer(offer_id)

    if offer.status != "Pending":
        flash(
            "Only pending offers can be cancelled.",
            "warning",
        )
        return redirect(
            url_for(
                "recruiter.offer_details",
                offer_id=offer.id,
            )
        )

    try:
        offer.status = "Cancelled"
        offer.application.status = "Selected"

        notify_candidate(
            offer.application.candidate_id,
            f"Your job offer for {offer.application.job.title} "
            "has been cancelled.",
        )

        db.session.commit()

        flash(
            "Job offer cancelled successfully.",
            "success",
        )

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Job offer cancellation failed"
        )
        flash(
            "Unable to cancel job offer.",
            "danger",
        )

    return redirect(
        url_for(
            "recruiter.offer_details",
            offer_id=offer.id,
        )
    )


# =====================================================
# 21. DOWNLOAD CANDIDATE RESUME
# =====================================================

@recruiter.route("/resume/<int:application_id>")
@role_required("recruiter")
def download_resume(application_id):

    application = get_recruiter_application(application_id)

    if not application.resume:
        flash(
            "Resume file not found.",
            "danger",
        )
        return redirect_to_application(application)

    filename = os.path.basename(application.resume)
    folder = get_upload_folder()
    path = os.path.join(folder, filename)

    if not os.path.isfile(path):
        flash(
            "Resume file not found.",
            "danger",
        )
        return redirect_to_application(application)

    return send_from_directory(
        folder,
        filename,
        as_attachment=True,
        download_name="Resume.pdf",
    )
