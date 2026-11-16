import calendar
import hmac
from datetime import date
from sqlalchemy.exc import IntegrityError
from extensions import db
from models import Subscription, Delivery, DeliveryExec
from flask import current_app


def make_qr_hash(delivery_id, sub_id, scheduled_date):
    secret = current_app.config.get('QR_SECRET')
    if not secret:
        raise RuntimeError('QR_SECRET is required to sign delivery codes')
    message = f'{delivery_id}|{sub_id}|{scheduled_date.isoformat()}'.encode()
    return hmac.digest(str(secret).encode(), message, 'sha256').hex()


def is_due(sub, day):
    if sub.status != 'ACTIVE' or sub.start_date > day or (sub.end_date and sub.end_date < day):
        return False
    if sub.plan_type == 'DAILY':
        return True
    if sub.plan_type == 'WEEKLY':
        return (day - sub.start_date).days % 7 == 0
    if sub.plan_type == 'MONTHLY':
        months_apart = (day.year - sub.start_date.year) * 12 + day.month - sub.start_date.month
        if months_apart < 0:
            return False
        due_day = min(sub.start_date.day, calendar.monthrange(day.year, day.month)[1])
        return day.day == due_day
    return False


def generate_schedule(day):
    created = 0
    for sub in Subscription.query.filter_by(status='ACTIVE').all():
        if not is_due(sub, day):
            continue
        if Delivery.query.filter_by(sub_id=sub.sub_id, scheduled_date=day).first():
            continue
        executives = DeliveryExec.query.filter_by(assigned_area=sub.user.area, is_active=True).all()
        if not executives:
            continue
        executive = min(executives, key=lambda e: Delivery.query.filter_by(
            exec_id=e.exec_id, scheduled_date=day).count())
        # Savepoint keeps concurrent scheduler attempts from aborting the whole batch;
        # the database unique constraint remains the final duplicate guard.
        try:
            with db.session.begin_nested():
                delivery = Delivery(sub_id=sub.sub_id, exec_id=executive.exec_id,
                                    scheduled_date=day, status='PENDING')
                db.session.add(delivery)
                db.session.flush()
                delivery.qr_hash = make_qr_hash(delivery.delivery_id, delivery.sub_id, day)
            created += 1
        except IntegrityError:
            continue
    db.session.commit()
    return created
