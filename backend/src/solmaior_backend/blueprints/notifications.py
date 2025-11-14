from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.notification_service import NotificationService

notifications = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications.route("/", methods=["GET"])
@login_required
def get_notifications():
    """Get user notifications."""
    limit = request.args.get('limit', 50, type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'

    service = NotificationService(db.session)
    notifications_list = service.get_user_notifications(
        current_user.id,
        limit=limit,
        unread_only=unread_only
    )

    return jsonify([{
        'id': str(n.id),
        'title': n.title,
        'message': n.message,
        'type': n.type,
        'category': n.category,
        'priority': n.priority,
        'read': n.read,
        'read_at': n.read_at.isoformat() if n.read_at else None,
        'action_url': n.action_url,
        'action_label': n.action_label,
        'created_at': n.created_at.isoformat(),
        'expires_at': n.expires_at.isoformat() if n.expires_at else None
    } for n in notifications_list])


@notifications.route("/unread-count", methods=["GET"])
@login_required
def get_unread_count():
    """Get count of unread notifications."""
    service = NotificationService(db.session)
    count = service.get_unread_count(current_user.id)

    return jsonify({'count': count})


@notifications.route("/<notification_id>/read", methods=["PUT"])
@login_required
def mark_as_read(notification_id):
    """Mark a notification as read."""
    service = NotificationService(db.session)
    success = service.mark_notification_read(notification_id, current_user.id)

    if success:
        return jsonify({'message': 'Notification marked as read'})
    else:
        return jsonify({'error': 'Notification not found'}), 404


@notifications.route("/read-all", methods=["PUT"])
@login_required
def mark_all_as_read():
    """Mark all user notifications as read."""
    service = NotificationService(db.session)
    count = service.mark_all_notifications_read(current_user.id)

    return jsonify({
        'message': f'Marked {count} notifications as read',
        'count': count
    })


@notifications.route("/preferences", methods=["GET"])
@login_required
def get_preferences():
    """Get user notification preferences."""
    service = NotificationService(db.session)
    preferences = service.get_user_preferences(current_user.id)

    return jsonify(preferences)


@notifications.route("/preferences", methods=["PUT"])
@login_required
def update_preferences():
    """Update user notification preferences."""
    data = request.get_json()

    # Validate preferences
    valid_keys = {
        'email_enabled', 'sms_enabled', 'push_enabled',
        'lesson_reminders', 'payment_reminders', 'reschedule_notifications',
        'feedback_notifications', 'homework_notifications', 'recital_notifications',
        'marketing_emails', 'reminder_hours_before'
    }

    preferences = {}
    for key, value in data.items():
        if key in valid_keys:
            preferences[key] = value

    service = NotificationService(db.session)
    success = service.update_user_preferences(current_user.id, preferences)

    if success:
        return jsonify({'message': 'Preferences updated successfully'})
    else:
        return jsonify({'error': 'Failed to update preferences'}), 500


@notifications.route("/test", methods=["POST"])
@login_required
def test_notification():
    """Send a test notification (for development/testing)."""
    service = NotificationService(db.session)

    from solmaior_backend.services.notification_service import NotificationData

    test_data = NotificationData(
        title="Notificação de Teste",
        message="Esta é uma notificação de teste para verificar se o sistema está funcionando corretamente.",
        type="info",
        category="system",
        action_url="/portal/dashboard",
        action_label="Ir ao Dashboard"
    )

    results = service.send_notification(
        current_user.id,
        current_user.school_id,
        test_data,
        ["in_app", "email"]
    )

    return jsonify({
        'message': 'Test notification sent',
        'results': results
    })