from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import CustomerAddress, Order, OrderItem, Product, User
from services.audit import record_audit
from services.inventory import add_stock, adjust_stock
from services.notifications import notify_user
from . import role_required

bp = Blueprint('orders', __name__, url_prefix='/api/orders')
CENT = Decimal('0.01')


def serialize_order(order):
    return {
        'order_id': order.order_id, 'user_id': order.user_id, 'status': order.status,
        'subtotal': str(order.subtotal), 'tax_amount': str(order.tax_amount),
        'discount_amount': str(order.discount_amount), 'total_amount': str(order.total_amount),
        'created_at': order.created_at.isoformat(),
        'items': [{'item_id': item.item_id, 'product_id': item.product_id,
                   'product_name': item.product_name, 'unit': item.unit,
                   'quantity': str(item.quantity), 'unit_price': str(item.unit_price),
                   'line_total': str(item.line_total)} for item in order.items],
    }


def _page_args():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
        return page, per_page
    except (TypeError, ValueError):
        return None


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
    for product, quantity, line_total in lines:
        db.session.add(OrderItem(order_id=order.order_id, product_id=product.product_id,
                                 product_name=product.name, unit=product.unit, quantity=quantity,
                                 unit_price=product.price_per_unit, line_total=line_total))
        adjust_stock(product, quantity, movement_type='ORDER', actor_user_id=user_id,
                     reference_type='order', reference_id=order.order_id)
    notify_user(db.session.get(User, user_id), 'Order received',
                f'Order #{order.order_id} was received for ₹{order.total_amount:.2f}.')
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
    pagination = _page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    result = Order.query.filter_by(user_id=int(get_jwt_identity())).order_by(
        Order.created_at.desc(), Order.order_id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize_order(order) for order in result.items], page=page,
                   per_page=per_page, total=result.total, pages=result.pages)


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
    pagination = _page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    result = Order.query.order_by(Order.created_at.desc(), Order.order_id.desc()).paginate(
        page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize_order(order) for order in result.items], page=page,
                   per_page=per_page, total=result.total, pages=result.pages)


@bp.patch('/<int:order_id>/status')
@role_required('ADMIN')
def update_status(order_id):
    order = db.session.scalar(select(Order).where(Order.order_id == order_id).with_for_update())
    if not order:
        return jsonify(error='Order not found'), 404
    status = (request.get_json(silent=True) or {}).get('status')
    if status not in ('FULFILLED', 'CANCELLED'):
        return jsonify(error='Status must be FULFILLED or CANCELLED'), 400
    if order.status != 'CONFIRMED':
        return jsonify(error=f'Cannot change an order in {order.status} status'), 409
    if status == 'CANCELLED':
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
