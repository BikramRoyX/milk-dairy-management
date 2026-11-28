from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, timedelta
import secrets

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import CustomerAddress, Delivery, DeliveryExec, Order, OrderItem, Product, User
from services.audit import record_audit
from services.delivery import business_today, make_qr_hash, qr_expiry
from services.inventory import add_stock, adjust_stock
from services.notifications import notify_user
from . import page_args, paginate_query, role_required

bp = Blueprint('orders', __name__, url_prefix='/api/orders')
CENT = Decimal('0.01')


def serialize_order(order):
    delivery_dates = [item.delivery.scheduled_date for item in order.items if item.delivery]
    all_assigned = bool(order.items) and all(
        item.delivery and item.delivery.executive and item.delivery.executive.is_active
        for item in order.items
    )
    return {
        'order_id': order.order_id, 'user_id': order.user_id, 'customer_name': order.user.name,
        'status': order.status,
        'subtotal': str(order.subtotal), 'tax_amount': str(order.tax_amount),
        'discount_amount': str(order.discount_amount), 'total_amount': str(order.total_amount),
        'created_at': order.created_at.isoformat(),
        'delivery_date': min(delivery_dates).isoformat() if delivery_dates else None,
        'assignment_status': 'ASSIGNED' if all_assigned else 'AWAITING_ASSIGNMENT',
        'items': [{'item_id': item.item_id, 'product_id': item.product_id,
                   'product_name': item.product_name, 'unit': item.unit,
                   'quantity': str(item.quantity), 'unit_price': str(item.unit_price),
                   'line_total': str(item.line_total),
                   'delivery_id': item.delivery.delivery_id if item.delivery else None,
                   'delivery_status': item.delivery.status if item.delivery else None}
                  for item in order.items],
    }


def _select_delivery_exec(area, scheduled_date):
    candidates = DeliveryExec.query.filter_by(assigned_area=area, is_active=True).order_by(
        DeliveryExec.exec_id).all()
    if not candidates:
        return None
    counts = dict(
        db.session.query(Delivery.exec_id, func.count(Delivery.delivery_id))
        .filter(Delivery.exec_id.in_([executive.exec_id for executive in candidates]),
                Delivery.scheduled_date == scheduled_date)
        .group_by(Delivery.exec_id)
        .all()
    )
    return min(candidates, key=lambda executive: counts.get(executive.exec_id, 0))


@bp.post('/')
@role_required('CUSTOMER')
def create():
    user_id = int(get_jwt_identity())
    key = (request.headers.get('Idempotency-Key') or '').strip()
    if not key or len(key) > 80:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    previous = Order.query.filter_by(user_id=user_id, idempotency_key=key).first()
    if previous:
        return jsonify({**serialize_order(previous), 'idempotent_replay': True}), 200
    data = request.get_json(silent=True) or {}
    today = business_today()
    try:
        scheduled_date = date.fromisoformat(data['delivery_date']) if data.get('delivery_date') else today + timedelta(days=1)
    except (TypeError, ValueError):
        return jsonify(error='delivery_date must use YYYY-MM-DD format'), 400
    if scheduled_date < today or scheduled_date > today + timedelta(days=60):
        return jsonify(error='Choose a delivery date from today through the next 60 days'), 400
    items = data.get('items')
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        return jsonify(error='Order must contain between 1 and 50 items'), 400
    normalized = []
    seen = set()
    try:
        for item in items:
            product_id = int(item['product_id'])
            quantity = Decimal(str(item['quantity']))
            if product_id in seen or not quantity.is_finite() or quantity <= 0 or quantity.as_tuple().exponent < -2:
                raise ValueError
            seen.add(product_id)
            normalized.append((product_id, quantity))
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return jsonify(error='Each order item needs a unique product_id and a positive quantity with at most two decimals'), 400
    address = None
    if data.get('address_id') is not None:
        try:
            address_id = int(data['address_id'])
        except (TypeError, ValueError):
            return jsonify(error='Delivery address not found'), 404
        address = CustomerAddress.query.filter_by(address_id=address_id, user_id=user_id,
                                                   is_active=True).first()
        if not address:
            return jsonify(error='Delivery address not found'), 404
    product_ids = sorted(product_id for product_id, _ in normalized)
    products = db.session.scalars(select(Product).where(Product.product_id.in_(product_ids)).order_by(
        Product.product_id).with_for_update()).all()
    by_id = {product.product_id: product for product in products}
    if len(by_id) != len(product_ids):
        return jsonify(error='One or more products are unavailable'), 409
    for product_id, quantity in normalized:
        product = by_id[product_id]
        if not product.is_active or product.stock_qty < quantity:
            return jsonify(error=f'Insufficient stock or unavailable product: {product.name}'), 409
    lines = [(by_id[product_id], quantity,
              (quantity * by_id[product_id].price_per_unit).quantize(CENT, rounding=ROUND_HALF_UP))
             for product_id, quantity in normalized]
    subtotal = sum((line_total for _, _, line_total in lines), Decimal('0')).quantize(CENT)
    # Tax and discounts remain zero until the approved project policy defines applicable rates.
    order = Order(user_id=user_id, address_id=address.address_id if address else None,
                  idempotency_key=key, status='CONFIRMED', subtotal=subtotal,
                  tax_amount=Decimal('0'), discount_amount=Decimal('0'), total_amount=subtotal)
    db.session.add(order)
    db.session.flush()
    customer = db.session.get(User, user_id)
    delivery_area = address.area if address else customer.area
    executive = _select_delivery_exec(delivery_area, scheduled_date)
    expiry = qr_expiry(scheduled_date)
    for product, quantity, line_total in lines:
        item = OrderItem(order_id=order.order_id, product_id=product.product_id,
                         product_name=product.name, unit=product.unit, quantity=quantity,
                         unit_price=product.price_per_unit, line_total=line_total)
        db.session.add(item)
        db.session.flush()
        delivery = Delivery(
            order_item_id=item.item_id, exec_id=executive.exec_id if executive else None,
            scheduled_date=scheduled_date, status='PENDING', qr_nonce=secrets.token_urlsafe(18),
            qr_expires_at=expiry,
        )
        db.session.add(delivery)
        db.session.flush()
        delivery.qr_hash = make_qr_hash(
            delivery.delivery_id, None, scheduled_date, delivery.qr_nonce, expiry,
            customer_id=user_id, order_item_id=item.item_id,
        )
        adjust_stock(product, quantity, movement_type='ORDER', actor_user_id=user_id,
                     reference_type='order', reference_id=order.order_id)
        if executive:
            notify_user(executive.user, 'Delivery assigned',
                        f'Order #{order.order_id}: {product.name} is assigned for '
                        f'{scheduled_date.isoformat()}.')
    assignment_status = 'ASSIGNED' if executive else 'AWAITING_ASSIGNMENT'
    if executive:
        customer_message = (f'Order #{order.order_id} was received for ₹{order.total_amount:.2f} '
                            f'and scheduled for {scheduled_date.isoformat()}.')
    else:
        customer_message = (f'Order #{order.order_id} was received, but your area has no active '
                            'delivery executive yet. The dairy team has been notified and will '
                            'confirm the assignment.')
    notify_user(customer, 'Order received', customer_message)
    for administrator in User.query.filter_by(role='ADMIN', is_active=True).all():
        notify_user(administrator, 'New customer order',
                    f'{customer.name} placed order #{order.order_id} for {scheduled_date.isoformat()}.')
    record_audit(user_id, 'order.create', 'order', order.order_id, {'total': str(subtotal)})
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        previous = Order.query.filter_by(user_id=user_id, idempotency_key=key).first()
        if previous:
            return jsonify({**serialize_order(previous), 'idempotent_replay': True}), 200
        return jsonify(error='Order could not be created'), 409
    return jsonify(serialize_order(order)), 201


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = Order.query.filter_by(user_id=int(get_jwt_identity()))
    search = request.args.get('q', '').strip()[:100]
    if search:
        conditions = [Order.status.ilike(f'%{search}%')]
        if search.isdigit():
            conditions.append(Order.order_id == int(search))
        query = query.filter(or_(*conditions))
    status = request.args.get('status', '').strip().upper()
    if status:
        if status not in ('CONFIRMED', 'FULFILLED', 'CANCELLED'):
            return jsonify(error='Invalid order status filter'), 400
        query = query.filter(Order.status == status)
    items, total, pages = paginate_query(
        query.order_by(Order.created_at.desc(), Order.order_id.desc()),
        Order.order_id, page, per_page,
    )
    return jsonify(items=[serialize_order(order) for order in items], page=page,
                   per_page=per_page, total=total, pages=pages)


@bp.get('/<int:order_id>')
@role_required('CUSTOMER', 'ADMIN')
def get_order(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != int(get_jwt_identity()) and get_jwt().get('role') != 'ADMIN':
        return jsonify(error='Forbidden'), 403
    return jsonify(serialize_order(order))


@bp.get('/')
@role_required('ADMIN')
def listing():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = Order.query.join(User, Order.user_id == User.user_id)
    search = request.args.get('q', '').strip()[:100]
    if search:
        conditions = [Order.status.ilike(f'%{search}%'), User.name.ilike(f'%{search}%')]
        if search.isdigit():
            conditions.append(Order.order_id == int(search))
        query = query.filter(or_(*conditions))
    status = request.args.get('status', '').strip().upper()
    if status:
        if status not in ('CONFIRMED', 'FULFILLED', 'CANCELLED'):
            return jsonify(error='Invalid order status filter'), 400
        query = query.filter(Order.status == status)
    items, total, pages = paginate_query(
        query.order_by(Order.created_at.desc(), Order.order_id.desc()),
        Order.order_id, page, per_page,
    )
    return jsonify(items=[serialize_order(order) for order in items], page=page,
                   per_page=per_page, total=total, pages=pages)


@bp.patch('/<int:order_id>/status')
@role_required('ADMIN', 'CUSTOMER')
def update_status(order_id):
    order = db.session.scalar(select(Order).where(Order.order_id == order_id).with_for_update())
    if not order:
        return jsonify(error='Order not found'), 404
    status = (request.get_json(silent=True) or {}).get('status')
    actor_role = get_jwt().get('role')
    if status != 'CANCELLED' and actor_role != 'ADMIN':
        return jsonify(error='Customers may only cancel eligible orders'), 403
    if status not in ('FULFILLED', 'CANCELLED'):
        return jsonify(error='Status must be FULFILLED or CANCELLED'), 400
    if actor_role == 'CUSTOMER' and order.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    if order.status != 'CONFIRMED':
        return jsonify(error=f'Cannot change an order in {order.status} status'), 409
    item_ids = [item.item_id for item in order.items]
    deliveries = Delivery.query.filter(Delivery.order_item_id.in_(item_ids)).with_for_update().all() if item_ids else []
    if actor_role == 'CUSTOMER' and (status != 'CANCELLED' or any(
            delivery.scheduled_date <= business_today() for delivery in deliveries)):
        return jsonify(error='Customers may cancel only orders scheduled for a future date'), 409
    if status == 'FULFILLED':
        if len(deliveries) != len(order.items) or any(row.status != 'DELIVERED' for row in deliveries):
            return jsonify(error='Order can be fulfilled only after every delivery is QR-confirmed'), 409
    if status == 'CANCELLED':
        if any(row.status == 'DELIVERED' for row in deliveries):
            return jsonify(error='An order with a completed delivery cannot be cancelled'), 409
        for delivery in deliveries:
            if delivery.status == 'PENDING':
                delivery.status = 'SKIPPED'
                delivery.qr_hash = None
                delivery.exception_reason = 'Order cancelled by dairy administrator'
        for item in order.items:
            product = db.session.scalar(select(Product).where(Product.product_id == item.product_id).with_for_update())
            add_stock(product, item.quantity, movement_type='REVERSAL', actor_user_id=int(get_jwt_identity()),
                      reference_type='order', reference_id=order.order_id, note='Order cancelled')
    order.status = status
    notify_user(order.user, 'Order status updated',
                f'Order #{order.order_id} is now {status.lower()}.')
    record_audit(int(get_jwt_identity()), 'order.status_update', 'order', order.order_id, {'status': status})
    db.session.commit()
    return jsonify(serialize_order(order))
