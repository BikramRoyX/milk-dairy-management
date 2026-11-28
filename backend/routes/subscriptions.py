from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity
from sqlalchemy import select

from extensions import db
from models import Delivery, Product, Subscription, SubscriptionSkip, User
from services.delivery import business_today, is_due
from services.audit import record_audit
from services.notifications import notify_user
from . import page_args, paginate_query, role_required

bp = Blueprint('subscriptions', __name__, url_prefix='/api/subscriptions')
PLANS = ('DAILY', 'WEEKLY', 'MONTHLY')
TRANSITIONS = {'pause': ('ACTIVE', 'PAUSED'), 'resume': ('PAUSED', 'ACTIVE'),
               'cancel': (('ACTIVE', 'PAUSED'), 'CANCELLED')}


def serialize(subscription):
    return {'sub_id': subscription.sub_id, 'user_id': subscription.user_id,
            'customer_name': subscription.user.name,
            'product_id': subscription.product_id, 'product': subscription.product.name,
            'quantity': str(subscription.quantity),
            'unit_price': str(subscription.unit_price or subscription.product.price_per_unit),
            'plan_type': subscription.plan_type, 'status': subscription.status,
            'start_date': subscription.start_date.isoformat(),
            'end_date': subscription.end_date.isoformat() if subscription.end_date else None}


def _filters(query):
    search = request.args.get('q', '').strip()[:100]
    status = request.args.get('status', '').strip().upper()
    if status and status not in ('ACTIVE', 'PAUSED', 'CANCELLED'):
        return None
    if search:
        from sqlalchemy import or_
        query = query.join(Product, Subscription.product_id == Product.product_id)
        if get_jwt().get('role') == 'ADMIN':
            query = query.join(User, Subscription.user_id == User.user_id)
            query = query.filter(or_(Product.name.ilike(f'%{search}%'),
                                     User.name.ilike(f'%{search}%'),
                                     Subscription.status.ilike(f'%{search}%')))
        else:
            query = query.filter(or_(Product.name.ilike(f'%{search}%'),
                                     Subscription.status.ilike(f'%{search}%')))
    if status:
        query = query.filter(Subscription.status == status)
    return query


@bp.post('/')
@role_required('CUSTOMER')
def create():
    data = request.get_json(silent=True) or {}
    product = db.session.get(Product, data.get('product_id'))
    if not product or not product.is_active:
        return jsonify(error='Product not available'), 404
    try:
        quantity = Decimal(str(data.get('quantity')))
        start = date.fromisoformat(data['start_date']) if data.get('start_date') else business_today()
        end = date.fromisoformat(data['end_date']) if data.get('end_date') else None
    except (InvalidOperation, ValueError, TypeError):
        return jsonify(error='Invalid quantity or date'), 400
    if (not quantity.is_finite() or quantity <= 0 or quantity.as_tuple().exponent < -2
            or data.get('plan_type') not in PLANS or start < business_today() or (end and end < start)):
        return jsonify(error='Invalid quantity, plan or date range'), 400
    if product.stock_qty < quantity:
        return jsonify(error='Insufficient stock'), 409
    subscription = Subscription(user_id=int(get_jwt_identity()), product_id=product.product_id,
                                quantity=quantity, unit_price=product.price_per_unit,
                                plan_type=data['plan_type'], start_date=start, end_date=end)
    db.session.add(subscription)
    db.session.flush()
    customer = db.session.get(User, subscription.user_id)
    notify_user(customer, 'Subscription started',
                f'{product.name} recurring delivery starts {start.isoformat()}.')
    for administrator in User.query.filter_by(role='ADMIN', is_active=True).all():
        notify_user(administrator, 'New customer subscription',
                    f'{customer.name} started a {subscription.plan_type.lower()} {product.name} subscription.')
    record_audit(subscription.user_id, 'subscription.create', 'subscription', subscription.sub_id)
    db.session.commit()
    return jsonify(serialize(subscription)), 201


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = _filters(Subscription.query.filter_by(user_id=int(get_jwt_identity())))
    if query is None:
        return jsonify(error='Invalid subscription status filter'), 400
    items, total, pages = paginate_query(
        query.order_by(Subscription.sub_id.desc()), Subscription.sub_id, page, per_page,
    )
    counts = dict(db.session.query(Subscription.status, db.func.count(Subscription.sub_id)).filter_by(
        user_id=int(get_jwt_identity())).group_by(Subscription.status).all())
    return jsonify(items=[serialize(row) for row in items], page=page, per_page=per_page,
                   total=total, pages=pages, status_counts=counts)


@bp.get('/all')
@role_required('ADMIN')
def all_subscriptions():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = _filters(Subscription.query)
    if query is None:
        return jsonify(error='Invalid subscription status filter'), 400
    items, total, pages = paginate_query(
        query.order_by(Subscription.sub_id.desc()), Subscription.sub_id, page, per_page,
    )
    return jsonify(items=[serialize(row) for row in items], page=page, per_page=per_page,
                   total=total, pages=pages)


@bp.patch('/<int:sub_id>/<action>')
@role_required('CUSTOMER', 'ADMIN')
def change(sub_id, action):
    if action not in TRANSITIONS:
        return jsonify(error='Unknown action'), 400
    subscription = db.session.scalar(select(Subscription).where(
        Subscription.sub_id == sub_id).with_for_update())
    if not subscription:
        return jsonify(error='Subscription not found'), 404
    actor_id = int(get_jwt_identity())
    if get_jwt().get('role') != 'ADMIN' and subscription.user_id != actor_id:
        return jsonify(error='Forbidden'), 403
    expected, status = TRANSITIONS[action]
    expected_statuses = expected if isinstance(expected, tuple) else (expected,)
    if subscription.status not in expected_statuses:
        return jsonify(error=f'Cannot {action} a {subscription.status} subscription'), 409
    subscription.status = status
    if action in ('pause', 'cancel'):
        pending = Delivery.query.filter(Delivery.sub_id == sub_id,
                                        Delivery.status == 'PENDING',
                                        Delivery.scheduled_date >= business_today()).with_for_update().all()
        for delivery in pending:
            delivery.status = 'SKIPPED'
            delivery.qr_hash = None
            delivery.exception_reason = f'Subscription {status.lower()}'
    notify_user(subscription.user, 'Subscription status updated',
                f'{subscription.product.name} subscription is now {status.lower()}.')
    record_audit(actor_id, f'subscription.{action}', 'subscription', sub_id)
    db.session.commit()
    return jsonify(serialize(subscription))


@bp.patch('/<int:sub_id>')
@role_required('CUSTOMER', 'ADMIN')
def update(sub_id):
    subscription = db.session.scalar(select(Subscription).where(
        Subscription.sub_id == sub_id).with_for_update())
    if not subscription:
        return jsonify(error='Subscription not found'), 404
    claims = get_jwt()
    actor_id = int(get_jwt_identity())
    is_admin = claims.get('role') == 'ADMIN'
    if not is_admin and subscription.user_id != actor_id:
        return jsonify(error='Forbidden'), 403
    data = request.get_json(silent=True) or {}
    if 'quantity' in data:
        try:
            quantity = Decimal(str(data['quantity']))
        except (InvalidOperation, TypeError):
            return jsonify(error='Invalid quantity'), 400
        if not quantity.is_finite() or quantity <= 0 or quantity.as_tuple().exponent < -2:
            return jsonify(error='Quantity must be positive with at most two decimals'), 400
        subscription.quantity = quantity
    if 'unit_price' in data:
        if not is_admin:
            return jsonify(error='Only administrators may set a subscription price'), 403
        try:
            price = Decimal(str(data['unit_price']))
        except (InvalidOperation, TypeError):
            return jsonify(error='Invalid unit price'), 400
        if not price.is_finite() or price <= 0 or price.as_tuple().exponent < -2:
            return jsonify(error='Unit price must be positive with at most two decimals'), 400
        subscription.unit_price = price
    if 'plan_type' in data:
        if data['plan_type'] not in PLANS:
            return jsonify(error='Invalid plan type'), 400
        subscription.plan_type = data['plan_type']
    if 'end_date' in data:
        try:
            end = date.fromisoformat(data['end_date']) if data['end_date'] else None
        except (TypeError, ValueError):
            return jsonify(error='Invalid end date'), 400
        if end and end < subscription.start_date:
            return jsonify(error='End date cannot precede start date'), 400
        subscription.end_date = end
    pending = Delivery.query.filter(Delivery.sub_id == sub_id,
                                   Delivery.status == 'PENDING',
                                   Delivery.scheduled_date >= business_today()).with_for_update().all()
    for delivery in pending:
        if ((subscription.end_date and delivery.scheduled_date > subscription.end_date)
                or ('plan_type' in data and not is_due(subscription, delivery.scheduled_date))):
            delivery.status = 'SKIPPED'
            delivery.qr_hash = None
            delivery.exception_reason = 'Subscription schedule changed'
    record_audit(actor_id, 'subscription.update', 'subscription', sub_id)
    db.session.commit()
    return jsonify(serialize(subscription))


@bp.post('/<int:sub_id>/skip')
@role_required('CUSTOMER')
def skip(sub_id):
    subscription = db.session.get(Subscription, sub_id)
    if not subscription:
        return jsonify(error='Subscription not found'), 404
    user_id = int(get_jwt_identity())
    if subscription.user_id != user_id:
        return jsonify(error='Forbidden'), 403
    if subscription.status != 'ACTIVE':
        return jsonify(error='Only active subscriptions can be skipped'), 409
    data = request.get_json(silent=True) or {}
    period_end = subscription.end_date or date.max
    reason = str(data.get('reason', '')).strip()[:240] or None

    # Accept either a single `date` or a vacation `from_date`/`to_date` range.
    raw_from = data.get('from_date')
    raw_to = data.get('to_date')
    if raw_from is not None or raw_to is not None:
        try:
            start = date.fromisoformat(raw_from or '')
            end = date.fromisoformat(raw_to or raw_from or '')
        except (TypeError, ValueError):
            return jsonify(error='Provide valid from_date and to_date (YYYY-MM-DD)'), 400
        if end < start:
            return jsonify(error='to_date must be on or after from_date'), 400
        if (end - start).days > 366:
            return jsonify(error='A vacation range cannot exceed one year'), 400
    else:
        try:
            start = end = date.fromisoformat(data.get('date', ''))
        except (TypeError, ValueError):
            return jsonify(error='A valid ISO delivery date or from_date/to_date range is required'), 400

    today = business_today()
    if start < today or not (subscription.start_date <= start <= period_end):
        return jsonify(error='Skip dates are outside the active subscription period'), 400
    if end > period_end:
        end = period_end

    created = 0
    day = start
    while day <= end:
        existing = db.session.scalar(select(SubscriptionSkip.skip_id).where(
            SubscriptionSkip.sub_id == sub_id, SubscriptionSkip.skip_date == day))
        if not existing:
            db.session.add(SubscriptionSkip(sub_id=sub_id, skip_date=day, reason=reason))
            created += 1
            delivery = db.session.scalar(select(Delivery).where(
                Delivery.sub_id == sub_id, Delivery.scheduled_date == day).with_for_update())
            if delivery and delivery.status == 'PENDING':
                delivery.status = 'SKIPPED'
                delivery.qr_hash = None
        day += timedelta(days=1)

    if created:
        record_audit(user_id, 'subscription.skip', 'subscription', sub_id,
                     {'from': start.isoformat(), 'to': end.isoformat(), 'days': created})
        notify_user(subscription.user, 'Delivery skipped',
                    f'{subscription.product.name} deliveries from {start.isoformat()} to {end.isoformat()} were skipped.')
    db.session.commit()
    return jsonify(message='Deliveries skipped', sub_id=sub_id, from_date=start.isoformat(),
                   to_date=end.isoformat(), days=created), 201 if created else 200


@bp.get('/<int:sub_id>/skips')
@role_required('CUSTOMER')
def list_skips(sub_id):
    subscription = db.session.get(Subscription, sub_id)
    if not subscription:
        return jsonify(error='Subscription not found'), 404
    if subscription.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    rows = db.session.scalars(select(SubscriptionSkip).where(
        SubscriptionSkip.sub_id == sub_id).order_by(SubscriptionSkip.skip_date)).all()
    return jsonify([{'skip_id': row.skip_id, 'skip_date': row.skip_date.isoformat(),
                     'reason': row.reason} for row in rows])


@bp.delete('/<int:sub_id>/skip/<int:skip_id>')
@role_required('CUSTOMER')
def delete_skip(sub_id, skip_id):
    subscription = db.session.get(Subscription, sub_id)
    if not subscription:
        return jsonify(error='Subscription not found'), 404
    if subscription.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    row = db.session.get(SubscriptionSkip, skip_id)
    if not row or row.sub_id != sub_id:
        return jsonify(error='Skip not found'), 404
    # Restore a still-pending delivery that this skip had marked SKIPPED.
    delivery = db.session.scalar(select(Delivery).where(
        Delivery.sub_id == sub_id, Delivery.scheduled_date == row.skip_date).with_for_update())
    if delivery and delivery.status == 'SKIPPED' and not delivery.qr_hash:
        delivery.status = 'PENDING'
        delivery.exception_reason = None
    record_audit(int(get_jwt_identity()), 'subscription.skip_delete', 'subscription', sub_id,
                 {'skip_id': skip_id, 'date': row.skip_date.isoformat()})
    db.session.delete(row)
    db.session.commit()
    return jsonify(message='Skip removed')
