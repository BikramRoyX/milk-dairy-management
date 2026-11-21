import hmac
import io
import json
import secrets
from datetime import date, datetime, timedelta, timezone

import qrcode
from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import select

from extensions import db
from models import Delivery, DeliveryExec, Order, OrderItem, Subscription
from services.audit import record_audit
from services.delivery import business_today, generate_schedule, make_qr_hash, qr_expiry
from services.inventory import adjust_stock
from services.notifications import notify_user
from . import role_required

bp = Blueprint('deliveries', __name__, url_prefix='/api/deliveries')


@bp.post('/generate')
@role_required('ADMIN')
def generate():
    data = request.get_json(silent=True) or {}
    raw_date = data.get('date')
    try:
        scheduled = date.fromisoformat(raw_date) if raw_date else business_today() + timedelta(days=1)
    except (TypeError, ValueError):
        return jsonify(error='date must use YYYY-MM-DD format'), 400
    today = business_today()
    if scheduled < today or scheduled > today + timedelta(days=60):
        return jsonify(error='Choose a date from today through the next 60 days'), 400
    created = generate_schedule(scheduled)
    return jsonify(message='Delivery schedule generated', date=scheduled.isoformat(), created=created)


def current_exec():
    return DeliveryExec.query.filter_by(user_id=int(get_jwt_identity()), is_active=True).first()


def _delivery_data(delivery):
    if delivery.subscription:
        customer = delivery.subscription.user
        product = delivery.subscription.product
        quantity = delivery.subscription.quantity
        source = 'SUBSCRIPTION'
        order_id = None
        address = customer.address
        phone = customer.phone
        area = customer.area
    else:
        item = delivery.order_item
        order = item.order
        customer = order.user
        product = item.product
        quantity = item.quantity
        source = 'ORDER'
        order_id = order.order_id
        address = order.address.address if order.address else customer.address
        phone = order.address.phone if order.address else customer.phone
        area = order.address.area if order.address else customer.area
    return {'delivery_id': delivery.delivery_id, 'sub_id': delivery.sub_id,
            'order_id': order_id, 'source': source,
            'exec_id': delivery.exec_id, 'scheduled_date': delivery.scheduled_date.isoformat(),
            'status': delivery.status, 'exception_reason': delivery.exception_reason,
            'executive': delivery.executive.user.name if delivery.executive else None,
            'confirmed_at': delivery.confirmed_at.isoformat() if delivery.confirmed_at else None,
            'customer': customer.name, 'phone': phone,
            'address': address, 'area': area,
            'product': product.name, 'quantity': str(quantity)}


def _delivery_customer(delivery):
    return delivery.subscription.user if delivery.subscription else delivery.order_item.order.user


def _delivery_product(delivery):
    return delivery.subscription.product if delivery.subscription else delivery.order_item.product


def _delivery_quantity(delivery):
    return delivery.subscription.quantity if delivery.subscription else delivery.order_item.quantity


def _delivery_area(delivery):
    if delivery.subscription:
        return delivery.subscription.user.area
    order = delivery.order_item.order
    return order.address.area if order.address else order.user.area


def _delivery_signature(delivery, customer_id):
    return make_qr_hash(delivery.delivery_id, delivery.sub_id, delivery.scheduled_date,
                        delivery.qr_nonce or '', delivery.qr_expires_at, customer_id,
                        order_item_id=delivery.order_item_id)


@bp.post('/verify')
@role_required('DELIVERY')
def verify():
    data = request.get_json(silent=True) or {}
    try:
        delivery_id = int(data.get('delivery_id'))
    except (TypeError, ValueError):
        return jsonify(error='Invalid QR code'), 400
    delivery = db.session.scalar(select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update())
    if not delivery or delivery.status != 'PENDING' or not delivery.qr_hash:
        return jsonify(error='QR code is invalid or already used'), 409
    executive = current_exec()
    if not executive or delivery.exec_id != executive.exec_id:
        return jsonify(error='Not your delivery'), 403
    today = business_today()
    if delivery.scheduled_date > today:
        return jsonify(error='This delivery is not scheduled for today'), 409
    if delivery.scheduled_date < today:
        delivery.status = 'EXPIRED'
        delivery.qr_hash = None
        delivery.exception_reason = 'Delivery window elapsed without confirmation'
        customer = _delivery_customer(delivery)
        product = _delivery_product(delivery)
        notify_user(customer, 'Delivery missed',
                    f'{product.name} delivery scheduled for '
                    f'{delivery.scheduled_date.isoformat()} was not confirmed.')
        db.session.commit()
        return jsonify(error='Delivery date has passed'), 410
    now = datetime.now(timezone.utc)
    if not delivery.qr_expires_at or delivery.qr_expires_at <= now:
        delivery.status = 'EXPIRED'
        delivery.qr_hash = None
        delivery.exception_reason = 'QR verification window elapsed'
        customer = _delivery_customer(delivery)
        product = _delivery_product(delivery)
        notify_user(customer, 'Delivery missed',
                    f'{product.name} delivery scheduled for '
                    f'{delivery.scheduled_date.isoformat()} was not confirmed.')
        db.session.commit()
        return jsonify(error='QR code has expired'), 410
    customer = _delivery_customer(delivery)
    product = _delivery_product(delivery)
    expected = _delivery_signature(delivery, customer.user_id)
    # Accept existing day-bound payloads during rollout; their HMAC still binds the
    # delivery and subscription, and ownership/assignment are checked independently.
    previous_format = make_qr_hash(delivery.delivery_id, delivery.sub_id, delivery.scheduled_date,
                                   delivery.qr_nonce or '', delivery.qr_expires_at)
    provided = str(data.get('hash', ''))
    new_signature = hmac.compare_digest(expected, provided) and hmac.compare_digest(expected, delivery.qr_hash)
    old_signature = hmac.compare_digest(previous_format, provided) and hmac.compare_digest(previous_format, delivery.qr_hash)
    if not (new_signature or old_signature):
        return jsonify(error='Invalid QR code'), 400
    if delivery.subscription:
        try:
            adjust_stock(product, delivery.subscription.quantity,
                         movement_type='DELIVERY', actor_user_id=executive.user_id,
                         reference_type='delivery', reference_id=delivery.delivery_id)
        except ValueError as error:
            db.session.rollback()
            return jsonify(error=str(error)), 409
    delivery.status = 'DELIVERED'
    delivery.confirmed_at = now
    order_id = None
    if delivery.order_item:
        order = delivery.order_item.order
        order_deliveries = Delivery.query.filter(Delivery.order_item_id.in_(
            [item.item_id for item in order.items])).all()
        if len(order_deliveries) == len(order.items) and all(row.status == 'DELIVERED' for row in order_deliveries):
            order.status = 'FULFILLED'
        order_id = order.order_id
    notify_user(customer, 'Delivery completed',
                f'{product.name} delivery for '
                f'{delivery.scheduled_date.isoformat()} was confirmed.')
    record_audit(executive.user_id, 'delivery.verify', 'delivery', delivery.delivery_id)
    db.session.commit()
    return jsonify(message='Delivery confirmed', delivery_id=delivery.delivery_id,
                   order_id=order_id, order_status=delivery.order_item.order.status if delivery.order_item else None)


@bp.get('/today')
@role_required('DELIVERY')
def today():
    executive = current_exec()
    if not executive:
        return jsonify(error='Executive profile not found'), 404
    rows = Delivery.query.filter_by(exec_id=executive.exec_id, scheduled_date=business_today()).order_by(
        Delivery.delivery_id).all()
    return jsonify([_delivery_data(row) for row in rows])


@bp.get('/history')
@role_required('DELIVERY')
def history():
    executive = current_exec()
    if not executive:
        return jsonify(error='Executive profile not found'), 404
    rows = Delivery.query.filter(Delivery.exec_id == executive.exec_id,
                                 Delivery.status.in_(('DELIVERED', 'FAILED', 'SKIPPED', 'EXPIRED'))).order_by(
        Delivery.scheduled_date.desc(), Delivery.delivery_id.desc()).limit(500).all()
    return jsonify([_delivery_data(row) for row in rows])


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    user_id = int(get_jwt_identity())
    rows = Delivery.query.outerjoin(Subscription, Delivery.sub_id == Subscription.sub_id).outerjoin(
        OrderItem, Delivery.order_item_id == OrderItem.item_id).outerjoin(
        Order, OrderItem.order_id == Order.order_id).filter(
        (Subscription.user_id == user_id) | (Order.user_id == user_id)).order_by(
        Delivery.scheduled_date.desc(), Delivery.delivery_id.desc()).limit(200).all()
    return jsonify([{'delivery_id': row.delivery_id, 'date': row.scheduled_date.isoformat(),
                     'product': _delivery_product(row).name, 'quantity': str(_delivery_quantity(row)),
                     'source': 'SUBSCRIPTION' if row.subscription else 'ORDER',
                     'order_id': row.order_item.order.order_id if row.order_item else None,
                     'status': row.status, 'exception_reason': row.exception_reason,
                     'confirmed_at': row.confirmed_at.isoformat() if row.confirmed_at else None}
                    for row in rows])


@bp.get('/<int:delivery_id>/qr.png')
@role_required('CUSTOMER')
def qr(delivery_id):
    delivery = db.get_or_404(Delivery, delivery_id)
    if _delivery_customer(delivery).user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    if delivery.status != 'PENDING' or not delivery.qr_hash:
        return jsonify(error='QR unavailable'), 409
    expires_at = delivery.qr_expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not expires_at or expires_at <= datetime.now(timezone.utc):
        return jsonify(error='QR expired'), 410
    payload = json.dumps({'delivery_id': delivery.delivery_id, 'hash': delivery.qr_hash}, separators=(',', ':'))
    buffer = io.BytesIO()
    qrcode.make(payload).save(buffer, format='PNG')
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png', download_name=f'delivery-{delivery_id}.png')


@bp.post('/<int:delivery_id>/fail')
@role_required('DELIVERY')
def fail(delivery_id):
    data = request.get_json(silent=True) or {}
    reason = data.get('reason')
    if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 240:
        return jsonify(error='A delivery exception reason is required'), 400
    delivery = db.session.scalar(select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update())
    executive = current_exec()
    if (not delivery or not executive or delivery.exec_id != executive.exec_id
            or delivery.status != 'PENDING' or delivery.scheduled_date != business_today()):
        return jsonify(error='Cannot update this delivery'), 409
    delivery.status = 'FAILED'
    delivery.exception_reason = reason.strip()
    delivery.qr_hash = None
    customer = _delivery_customer(delivery)
    product = _delivery_product(delivery)
    notify_user(customer, 'Delivery exception reported',
                f'{product.name} delivery for '
                f'{delivery.scheduled_date.isoformat()} could not be completed: '
                f'{delivery.exception_reason}')
    record_audit(executive.user_id, 'delivery.fail', 'delivery', delivery_id,
                 {'reason': delivery.exception_reason})
    db.session.commit()
    return jsonify(message='Marked as failed', delivery_id=delivery_id)


@bp.get('/schedule')
@role_required('ADMIN')
def schedule():
    try:
        day = date.fromisoformat(request.args.get('date', business_today().isoformat()))
    except ValueError:
        return jsonify(error='Invalid date'), 400
    rows = Delivery.query.filter_by(scheduled_date=day).order_by(Delivery.exec_id, Delivery.delivery_id).all()
    return jsonify([_delivery_data(row) for row in rows])


@bp.patch('/<int:delivery_id>/assignment')
@role_required('ADMIN')
def assign(delivery_id):
    delivery = db.session.scalar(select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update())
    if not delivery:
        return jsonify(error='Delivery not found'), 404
    data = request.get_json(silent=True) or {}
    exec_id = data.get('exec_id')
    executive = db.session.get(DeliveryExec, exec_id) if exec_id is not None else None
    if not executive or not executive.is_active:
        return jsonify(error='Active delivery executive not found'), 404
    if executive.assigned_area != _delivery_area(delivery):
        return jsonify(error='Executive area does not match customer area'), 409
    if delivery.status != 'PENDING':
        return jsonify(error='Only pending deliveries can be reassigned'), 409
    old_exec_id = delivery.exec_id
    delivery.exec_id = executive.exec_id
    customer = _delivery_customer(delivery)
    notify_user(executive.user, 'Delivery assigned',
                f'{_delivery_product(delivery).name} delivery for {customer.name} is assigned '
                f'for {delivery.scheduled_date.isoformat()}.')
    record_audit(int(get_jwt_identity()), 'delivery.assign', 'delivery', delivery_id,
                 {'old_exec_id': old_exec_id, 'exec_id': executive.exec_id})
    db.session.commit()
    return jsonify(_delivery_data(delivery))


@bp.post('/<int:delivery_id>/retry')
@role_required('ADMIN')
def retry(delivery_id):
    delivery = db.session.scalar(select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update())
    if not delivery:
        return jsonify(error='Delivery not found'), 404
    if delivery.status not in ('FAILED', 'EXPIRED'):
        return jsonify(error='Only failed or expired deliveries can be retried'), 409
    data = request.get_json(silent=True) or {}
    try:
        scheduled = date.fromisoformat(data['date']) if data.get('date') else business_today() + timedelta(days=1)
    except (TypeError, ValueError):
        return jsonify(error='date must use YYYY-MM-DD format'), 400
    today = business_today()
    if scheduled < today or scheduled > today + timedelta(days=60):
        return jsonify(error='Choose a retry date from today through the next 60 days'), 400

    customer = _delivery_customer(delivery)
    area = _delivery_area(delivery)
    candidates = DeliveryExec.query.filter_by(assigned_area=area, is_active=True).order_by(
        DeliveryExec.exec_id).all()
    if not candidates:
        return jsonify(error='No active delivery executive is assigned to the customer area'), 409
    if data.get('exec_id') is not None:
        try:
            executive = next((row for row in candidates if row.exec_id == int(data['exec_id'])), None)
        except (TypeError, ValueError):
            executive = None
        if not executive:
            return jsonify(error='Choose an active executive assigned to the customer area'), 409
    else:
        executive = min(candidates, key=lambda row: Delivery.query.filter_by(
            exec_id=row.exec_id, scheduled_date=scheduled).count())

    expiry = qr_expiry(scheduled)
    delivery.scheduled_date = scheduled
    delivery.exec_id = executive.exec_id
    delivery.status = 'PENDING'
    delivery.exception_reason = None
    delivery.confirmed_at = None
    delivery.qr_nonce = secrets.token_urlsafe(18)
    delivery.qr_expires_at = expiry
    delivery.qr_hash = _delivery_signature(delivery, customer.user_id)
    product = _delivery_product(delivery)
    notify_user(customer, 'Delivery rescheduled',
                f'{product.name} delivery is rescheduled for {scheduled.isoformat()}.')
    notify_user(executive.user, 'Delivery retry assigned',
                f'{product.name} delivery for {customer.name} is assigned for {scheduled.isoformat()}.')
    record_audit(int(get_jwt_identity()), 'delivery.retry', 'delivery', delivery.delivery_id,
                 {'date': scheduled.isoformat(), 'exec_id': executive.exec_id})
    db.session.commit()
    return jsonify(_delivery_data(delivery))
