import hashlib
import hmac
import secrets
from calendar import monthrange
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from extensions import db
from models import (Delivery, DeliveryExec, Subscription, SubscriptionSkip)
from services.audit import record_audit
from services.notifications import notify_user

BUSINESS_TZ = ZoneInfo('Asia/Kolkata')


def business_today():
    return datetime.now(BUSINESS_TZ).date()


def make_qr_hash(delivery_id, sub_id, scheduled_date, nonce='', expires_at=None,
                 customer_id=None, order_item_id=None):
    from flask import current_app
    if expires_at:
        # Keep QR signatures stable across MySQL's UTC-naive DATETIME storage.
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        expires = expires_at.astimezone(timezone.utc).replace(tzinfo=None).isoformat()
    else:
        expires = ''
    message_text = f'{delivery_id}|{customer_id or ""}|{sub_id or ""}|{scheduled_date.isoformat()}|{nonce}|{expires}'
    if order_item_id is not None:
        message_text += f'|order-item:{order_item_id}'
    message = message_text.encode()
    return hmac.new(current_app.config['QR_SECRET'].encode(), message, hashlib.sha256).hexdigest()


def qr_expiry(day):
    local_end = datetime.combine(day, time(23, 59, 59), tzinfo=BUSINESS_TZ)
    return local_end.astimezone(timezone.utc)


def is_due(subscription, day):
    if subscription.status != 'ACTIVE' or subscription.start_date > day:
        return False
    if subscription.end_date and subscription.end_date < day:
        return False
    elapsed = (day - subscription.start_date).days
    if subscription.plan_type == 'DAILY':
        return True
    if subscription.plan_type == 'WEEKLY':
        return elapsed % 7 == 0
    if subscription.plan_type == 'MONTHLY':
        target_day = min(subscription.start_date.day, monthrange(day.year, day.month)[1])
        return day.day == target_day
    return False


def generate_schedule(day):
    created = 0
    subscriptions = (
        Subscription.query
        .options(joinedload(Subscription.user), joinedload(Subscription.product))
        .filter_by(status='ACTIVE')
        .order_by(Subscription.sub_id)
        .all()
    )
    if not subscriptions:
        return 0
    skipped_sub_ids = {
        row[0] for row in db.session.query(SubscriptionSkip.sub_id).filter_by(skip_date=day).all()
    }
    existing_sub_ids = {
        row[0] for row in db.session.query(Delivery.sub_id)
        .filter(Delivery.scheduled_date == day, Delivery.sub_id.isnot(None))
        .all()
    }
    active_execs = (
        DeliveryExec.query
        .options(joinedload(DeliveryExec.user))
        .filter_by(is_active=True)
        .order_by(DeliveryExec.exec_id)
        .all()
    )
    execs_by_area = {}
    for executive in active_execs:
        execs_by_area.setdefault(executive.assigned_area, []).append(executive)
    exec_counts = dict(
        db.session.query(Delivery.exec_id, func.count(Delivery.delivery_id))
        .filter(Delivery.scheduled_date == day, Delivery.exec_id.isnot(None))
        .group_by(Delivery.exec_id)
        .all()
    )
    expiry = qr_expiry(day)
    for subscription in subscriptions:
        if not is_due(subscription, day):
            continue
        if subscription.sub_id in skipped_sub_ids or subscription.sub_id in existing_sub_ids:
            continue
        executives = execs_by_area.get(subscription.user.area) or []
        if not executives:
            continue
        executive = min(executives, key=lambda row: exec_counts.get(row.exec_id, 0))
        # The unique (sub_id, scheduled_date) constraint is the final concurrency
        # guard. Keep each attempted delivery in a savepoint so a retry/concurrent
        # worker does not roll back deliveries already scheduled in this batch.
        savepoint = db.session.begin_nested()
        try:
            delivery = Delivery(sub_id=subscription.sub_id, exec_id=executive.exec_id,
                                scheduled_date=day, status='PENDING',
                                qr_nonce=secrets.token_urlsafe(18), qr_expires_at=expiry)
            db.session.add(delivery)
            db.session.flush()
            delivery.qr_hash = make_qr_hash(delivery.delivery_id, subscription.sub_id, day,
                                            delivery.qr_nonce, expiry, subscription.user_id)
            notify_user(executive.user, 'Delivery assigned',
                        f'{subscription.product.name} for {subscription.user.name} is scheduled for {day.isoformat()}.')
            notify_user(subscription.user, 'Delivery scheduled',
                        f'{subscription.product.name} delivery is scheduled for {day.isoformat()}.')
            record_audit(None, 'delivery.schedule', 'delivery', delivery.delivery_id,
                         {'subscription_id': subscription.sub_id, 'date': day.isoformat()})
            savepoint.commit()
            exec_counts[executive.exec_id] = exec_counts.get(executive.exec_id, 0) + 1
            existing_sub_ids.add(subscription.sub_id)
            created += 1
        except IntegrityError:
            savepoint.rollback()
    db.session.commit()
    return created


def expire_missed_deliveries(before_day):
    """Close pending deliveries whose Asia/Kolkata delivery date has passed."""
    rows = Delivery.query.filter(Delivery.status == 'PENDING',
                                 Delivery.scheduled_date < before_day).order_by(
                                     Delivery.delivery_id).with_for_update().all()
    for delivery in rows:
        delivery.status = 'EXPIRED'
        delivery.qr_hash = None
        delivery.exception_reason = 'Delivery window elapsed without confirmation'
        if delivery.subscription:
            user = delivery.subscription.user
            product = delivery.subscription.product
        else:
            user = delivery.order_item.order.user
            product = delivery.order_item.product
        notify_user(user, 'Delivery missed',
                    f'{product.name} delivery scheduled for '
                    f'{delivery.scheduled_date.isoformat()} was not confirmed.')
        record_audit(None, 'delivery.missed', 'delivery', delivery.delivery_id,
                     {'date': delivery.scheduled_date.isoformat()})
    db.session.commit()
    return len(rows)
