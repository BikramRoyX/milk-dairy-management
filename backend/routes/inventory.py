from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Product, StockMovement, StockReceipt, Supplier
from services.audit import record_audit
from services.inventory import add_stock, adjust_stock
from . import page_args, paginate_query, role_required

bp = Blueprint('inventory', __name__, url_prefix='/api/inventory')


def _quantity(raw, positive=True):
    try:
        quantity = Decimal(str(raw))
    except (InvalidOperation, TypeError):
        return None
    if not quantity.is_finite() or (positive and quantity <= 0) or quantity.as_tuple().exponent < -2:
        return None
    return quantity


def _idempotency_key(product_id):
    key = (request.headers.get('Idempotency-Key') or '').strip()
    if not key or len(key) > 80:
        return None, None
    previous = StockMovement.query.filter_by(product_id=product_id, idempotency_key=key).first()
    if previous:
        product = db.session.get(Product, product_id)
        return key, (jsonify(product_id=product_id, stock_qty=str(product.stock_qty),
                             idempotent_replay=True), 200)
    return key, None


def _finish_stock_change(product_id, key, created_status=200, receipt_id=None):
    try:
        db.session.commit()
        product = db.session.get(Product, product_id)
        return jsonify(product_id=product_id, stock_qty=str(product.stock_qty),
                       **({'receipt_id': receipt_id} if receipt_id else {})), created_status
    except IntegrityError:
        db.session.rollback()
        previous = StockMovement.query.filter_by(product_id=product_id, idempotency_key=key).first()
        if not previous:
            return jsonify(error='Stock change could not be recorded'), 409
        product = db.session.get(Product, product_id)
        replay_receipt_id = previous.reference_id if previous.reference_type == 'stock_receipt' else None
        return jsonify(product_id=product_id, stock_qty=str(product.stock_qty),
                       idempotent_replay=True,
                       **({'receipt_id': replay_receipt_id} if replay_receipt_id else {})), 200


@bp.get('/low-stock')
@role_required('ADMIN')
def low_stock():
    rows = Product.query.filter(Product.is_active.is_(True), Product.stock_qty <= Product.reorder_level).order_by(
        Product.stock_qty, Product.name).all()
    return jsonify([{'product_id': product.product_id, 'name': product.name,
                     'stock_qty': str(product.stock_qty), 'reorder_level': str(product.reorder_level),
                     'unit': product.unit} for product in rows])


@bp.get('/movements')
@role_required('ADMIN')
def movement_list():
    pagination = page_args()
    try:
        product_id = int(request.args['product_id']) if request.args.get('product_id') else None
    except (TypeError, ValueError):
        return jsonify(error='Invalid filters'), 400
    if pagination is None:
        return jsonify(error='Invalid filters'), 400
    page, per_page = pagination
    query = StockMovement.query
    if product_id:
        query = query.filter_by(product_id=product_id)
    items, total, pages = paginate_query(
        query.order_by(StockMovement.created_at.desc(), StockMovement.movement_id.desc()),
        StockMovement.movement_id, page, per_page,
    )
    return jsonify(items=[{'movement_id': row.movement_id, 'product_id': row.product_id,
                           'movement_type': row.movement_type, 'quantity_delta': str(row.quantity_delta),
                           'stock_after': str(row.stock_after), 'reference_type': row.reference_type,
                           'reference_id': row.reference_id, 'note': row.note,
                           'created_at': row.created_at.isoformat()} for row in items],
                   page=page, per_page=per_page, total=total, pages=pages)


@bp.post('/<int:product_id>/restock')
@role_required('ADMIN')
def restock(product_id):
    key, replay = _idempotency_key(product_id)
    if replay:
        return replay
    if not key:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    quantity = _quantity((request.get_json(silent=True) or {}).get('quantity'))
    if quantity is None:
        return jsonify(error='Quantity must be positive with at most two decimals'), 400
    product = db.session.scalar(select(Product).where(Product.product_id == product_id).with_for_update())
    if not product:
        return jsonify(error='Product not found'), 404
    add_stock(product, quantity, movement_type='RESTOCK', actor_user_id=int(get_jwt_identity()),
              note='Manual restock', idempotency_key=key)
    return _finish_stock_change(product_id, key)


@bp.post('/<int:product_id>/adjust')
@role_required('ADMIN')
def adjust(product_id):
    key, replay = _idempotency_key(product_id)
    if replay:
        return replay
    if not key:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    data = request.get_json(silent=True) or {}
    delta = _quantity(data.get('quantity_delta'), positive=False)
    reason = data.get('reason')
    if delta is None or delta == 0 or not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 240:
        return jsonify(error='A non-zero quantity_delta and reason are required'), 400
    product = db.session.scalar(select(Product).where(Product.product_id == product_id).with_for_update())
    if not product:
        return jsonify(error='Product not found'), 404
    actor_id = int(get_jwt_identity())
    if delta < 0:
        adjust_stock(product, -delta, movement_type='ADJUSTMENT', actor_user_id=actor_id,
                     note=reason.strip(), idempotency_key=key)
    else:
        add_stock(product, delta, movement_type='ADJUSTMENT', actor_user_id=actor_id,
                  note=reason.strip(), idempotency_key=key)
    record_audit(actor_id, 'inventory.adjust', 'product', product_id,
                 {'quantity_delta': str(delta), 'reason': reason.strip()})
    return _finish_stock_change(product_id, key)


@bp.post('/<int:product_id>/receive')
@role_required('ADMIN')
def receive(product_id):
    key, replay = _idempotency_key(product_id)
    if replay:
        return replay
    if not key:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    data = request.get_json(silent=True) or {}
    quantity = _quantity(data.get('quantity'))
    cost = _quantity(data.get('unit_cost'), positive=False)
    if quantity is None or cost is None or cost < 0:
        return jsonify(error='Quantity must be positive and unit_cost cannot be negative'), 400
    product = db.session.scalar(select(Product).where(Product.product_id == product_id).with_for_update())
    supplier = db.session.get(Supplier, data.get('supplier_id'))
    if not product:
        return jsonify(error='Product not found'), 404
    if not supplier or not supplier.is_active:
        return jsonify(error='Supplier not found'), 404
    receipt = StockReceipt(product_id=product.product_id, supplier_id=supplier.supplier_id,
                           quantity=quantity, unit_cost=cost)
    db.session.add(receipt)
    db.session.flush()
    add_stock(product, quantity, movement_type='RECEIPT', actor_user_id=int(get_jwt_identity()),
              reference_type='stock_receipt', reference_id=receipt.receipt_id, idempotency_key=key)
    return _finish_stock_change(product_id, key, created_status=201, receipt_id=receipt.receipt_id)
