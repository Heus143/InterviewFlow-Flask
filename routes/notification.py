
from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import current_user

from models import db, Notification
from routes.auth import role_required


# =========================================
# NOTIFICATION BLUEPRINT
# =========================================

notifications = Blueprint(
    "notifications",
    __name__,
    url_prefix="/notifications"
)


# =========================================
# 1. VIEW ALL NOTIFICATIONS
# =========================================

@notifications.route("/")
@role_required("recruiter", "candidate")
def list_notifications():

    notification_list = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )

    unread_count = (
        Notification.query
        .filter_by(
            user_id=current_user.id,
            is_read=False
        )
        .count()
    )

    return render_template(
        "notifications/notifications.html",
        notifications=notification_list,
        unread_count=unread_count
    )


# =========================================
# 2. MARK INDIVIDUAL NOTIFICATION AS READ
# =========================================

@notifications.route(
    "/read/<int:notification_id>",
    methods=["POST"]
)
@role_required("recruiter", "candidate")
def mark_read(notification_id):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id
    ).first_or_404()

    if notification.is_read:

        flash(
            "This notification is already marked as read.",
            "info"
        )

        return redirect(
            url_for("notifications.list_notifications")
        )

    try:

        notification.is_read = True

        db.session.commit()

        flash(
            "Notification marked as read.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Error while marking notification as read"
        )

        flash(
            "Unable to update notification.",
            "danger"
        )

    return redirect(
        url_for("notifications.list_notifications")
    )


# =========================================
# 3. MARK ALL NOTIFICATIONS AS READ
# =========================================

@notifications.route(
    "/read-all",
    methods=["POST"]
)
@role_required("recruiter", "candidate")
def mark_all_read():

    try:

        Notification.query.filter_by(
            user_id=current_user.id,
            is_read=False
        ).update(
            {"is_read": True},
            synchronize_session=False
        )

        db.session.commit()

        flash(
            "All notifications marked as read.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Error while marking all notifications as read"
        )

        flash(
            "Unable to update notifications.",
            "danger"
        )

    return redirect(
        url_for("notifications.list_notifications")
    )

from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import current_user

from models import db, Notification
from routes.auth import role_required


# =========================================
# NOTIFICATION BLUEPRINT
# =========================================

notifications = Blueprint(
    "notifications",
    __name__,
    url_prefix="/notifications"
)


# =========================================
# 1. VIEW ALL NOTIFICATIONS
# =========================================

@notifications.route("/")
@role_required("recruiter", "candidate")
def list_notifications():

    notification_list = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )

    unread_count = (
        Notification.query
        .filter_by(
            user_id=current_user.id,
            is_read=False
        )
        .count()
    )

    return render_template(
        "notifications/notifications.html",
        notifications=notification_list,
        unread_count=unread_count
    )


# =========================================
# 2. MARK INDIVIDUAL NOTIFICATION AS READ
# =========================================

@notifications.route(
    "/read/<int:notification_id>",
    methods=["POST"]
)
@role_required("recruiter", "candidate")
def mark_read(notification_id):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id
    ).first_or_404()

    if notification.is_read:

        flash(
            "This notification is already marked as read.",
            "info"
        )

        return redirect(
            url_for("notifications.list_notifications")
        )

    try:

        notification.is_read = True

        db.session.commit()

        flash(
            "Notification marked as read.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Error while marking notification as read"
        )

        flash(
            "Unable to update notification.",
            "danger"
        )

    return redirect(
        url_for("notifications.list_notifications")
    )


# =========================================
# 3. MARK ALL NOTIFICATIONS AS READ
# =========================================

@notifications.route(
    "/read-all",
    methods=["POST"]
)
@role_required("recruiter", "candidate")
def mark_all_read():

    try:

        Notification.query.filter_by(
            user_id=current_user.id,
            is_read=False
        ).update(
            {"is_read": True},
            synchronize_session=False
        )

        db.session.commit()

        flash(
            "All notifications marked as read.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Error while marking all notifications as read"
        )

        flash(
            "Unable to update notifications.",
            "danger"
        )

    return redirect(
        url_for("notifications.list_notifications")
    )
