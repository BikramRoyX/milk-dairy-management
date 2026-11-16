from datetime import datetime, timedelta
from sqlalchemy import func
from extensions import db
from models import Product, StockReceipt, Supplier
from . import role_required
from flask import Blueprint, request, jsonify
from decimal import Decimal, InvalidOperation
from flask_jwt_extended import get_jwt_identity

bp = Blueprint('inventory', __name__, url_prefix='/api/inventory')


@bp.get('/low-stock')
@role_required('ADMIN')
def low_stock():
    rows = Product.query.filter(Product.is_active.is_(True), Product.stock_qty <= Product.reorder_level).all()
    return jsonify([dict(product_id=p.product_id, name=p.name, stock_qty=str(p.stock_qty),
                         reorder_level=str(p.reorder_level), unit=p.unit) for p in rows])


@bp.get('/movements')
@role_required('ADMIN')
def movements():
    from models import StockMovement
    limit = min(max(request.args.get('limit', default=100, type=int), 1), 500)
    rows = StockMovement.query.order_by(StockMovement.created_at.desc()).limit(limit).all()
    return jsonify([dict(movement_id=m.movement_id, product_id=m.product_id,
                         product=m.product.name, quantity_change=str(m.quantity_change),
                         quantity_after=str(m.quantity_after), reason=m.reason,
                         reference_id=m.reference_id, created_at=m.created_at.isoformat()) for m in rows])


@bp.post('/<int:product_id>/restock')
@role_required('ADMIN')
def restock(product_id):
    from models import StockMovement
    product = db.session.execute(db.select(Product).where(
        Product.product_id == product_id).with_for_update()).scalar_one_or_none()
    if not product:
        return jsonify(error='Product not found'), 404
    try:
        qty = Decimal(str((request.get_json(silent=True) or {}).get('quantity')))
    except (InvalidOperation, TypeError, ValueError):
        return jsonify(error='Invalid quantity'), 400
    if qty <= 0:
        return jsonify(error='Quantity must be positive'), 400
    product.stock_qty += qty
    db.session.add(StockMovement(product_id=product.product_id, quantity_change=qty,
                                 quantity_after=product.stock_qty, reason='RESTOCK',
                                 created_by=int(get_jwt_identity())))
    db.session.commit()
    return jsonify(product_id=product.product_id, stock_qty=str(product.stock_qty))


@bp.post('/<int:product_id>/receive')
@role_required('ADMIN')
def receive(product_id):
    from models import StockMovement
    product = db.session.execute(db.select(Product).where(
        Product.product_id == product_id).with_for_update()).scalar_one_or_none()
    if not product:
        return jsonify(error='Product not found'), 404
    data = request.get_json(silent=True) or {}
    supplier = db.session.get(Supplier, data.get('supplier_id'))
    if not supplier or not supplier.is_active:
        return jsonify(error='Supplier not found'), 404
    try:
        qty, cost = Decimal(str(data.get('quantity'))), Decimal(str(data.get('unit_cost')))
    except (InvalidOperation, TypeError, ValueError):
        return jsonify(error='Invalid quantity or cost'), 400
    if qty <= 0 or cost < 0:
        return jsonify(error='Quantity must be positive and cost not negative'), 400
    product.stock_qty += qty
    receipt = StockReceipt(product_id=product.product_id, supplier_id=supplier.supplier_id,
                           quantity=qty, unit_cost=cost)
    db.session.add(receipt)
    db.session.flush()
    db.session.add(StockMovement(product_id=product.product_id, quantity_change=qty,
                                 quantity_after=product.stock_qty, reason='RECEIPT',
                                 reference_id=receipt.receipt_id, created_by=int(get_jwt_identity())))
    db.session.commit()
    return jsonify(product_id=product.product_id, stock_qty=str(product.stock_qty), receipt_id=receipt.receipt_id), 201
