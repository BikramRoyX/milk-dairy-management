import smtplib
import logging
from email.message import EmailMessage

from flask import current_app
from sqlalchemy import event
from sqlalchemy.orm import Session

from extensions import db
from models import Notification

logger = logging.getLogger(__name__)
_EMAIL_QUEUE_KEY = 'dairyflow_email_notifications'


@event.listens_for(Session, 'after_commit')
def _send_queued_emails(session):
    # Nested savepoint commits must wait for the outer business transaction.
    if session.in_nested_transaction():
        return
    queued = session.info.pop(_EMAIL_QUEUE_KEY, [])
    for address, subject, message in queued:
        try:
            send_email(address, subject, message)
        except (OSError, smtplib.SMTPException, ValueError):
            logger.exception('Email notification delivery failed')


@event.listens_for(Session, 'after_rollback')
def _discard_rolled_back_emails(session):
    if not session.in_nested_transaction():
        session.info.pop(_EMAIL_QUEUE_KEY, None)


def send_email(address, subject, message):
    host = current_app.config.get('SMTP_HOST')
    if not host or not address:
        return False
    email = EmailMessage()
    email['Subject'] = subject
    email['From'] = current_app.config.get('SMTP_FROM') or current_app.config.get('SMTP_USER') or 'noreply@milkroute.local'
    email['To'] = address
    email.set_content(message)
    with smtplib.SMTP(host, current_app.config.get('SMTP_PORT', 587), timeout=10) as smtp:
        smtp.starttls()
        user = current_app.config.get('SMTP_USER')
        password = current_app.config.get('SMTP_PASS')
        if user and password:
            smtp.login(user, password)
        smtp.send_message(email)
    return True


def notify_user(user, subject, message, email=None):
    db.session.add(Notification(user_id=user.user_id, channel='IN_APP', subject=subject, message=message))
    enabled = current_app.config.get('EMAIL_NOTIFICATIONS_ENABLED', False) if email is None else email
    if enabled and current_app.config.get('SMTP_HOST') and user.email:
        db.session.info.setdefault(_EMAIL_QUEUE_KEY, []).append((user.email, subject, message))
