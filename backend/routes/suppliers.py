from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Product, StockReceipt, Supplier, SupplierPurchase, SupplierPurchaseItem
from services.audit import record_audit
from services.inventory import add_stock
from . import role_required

bp = Blueprint('suppliers', __name__, url_prefix='/api/suppliers')
CENT = Decimal('0.01')


def serial(supplier):
    return {'supplier_id': supplier.supplier_id, 'name': supplier.name, 'phone': supplier.phone,
            'address': supplier.address, 'is_active': supplier.is_active}


def _purchase_data(purchase):
    return {'purchase_id': purchase.purchase_id, 'supplier_id': purchase.supplier_id,
            'status': purchase.status, 'total_cost': str(purchase.total_cost),
            'received_at': purchase.received_at.isoformat(),
            'items': [{'product_id': item.product_id, 'product': item.product.name,
                       'quantity': str(item.quantity), 'unit_cost': str(item.unit_cost)}
                      for item in purchase.items]}


@bp.get('/')
@role_required('ADMIN')
def listing():
    rows = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    return jsonify([serial(supplier) for supplier in rows])


@bp.post('/')
@role_required('ADMIN')
def add():
    data = request.get_json(silent=True) or {}
    name, phone = data.get('name'), data.get('phone')
    if not isinstance(name, str) or not name.strip() or not isinstance(phone, str) or not phone.strip():
        return jsonify(error='Name and phone are required'), 400
    if len(name.strip()) > 100 or len(phone.strip()) > 15:
        return jsonify(error='Supplier name or phone is too long'), 400
    supplier = Supplier(name=name.strip(), phone=phone.strip(),
                        address=str(data.get('address', '')).strip() or None)
    db.session.add(supplier)
    db.session.flush()
    record_audit(int(get_jwt_identity()), 'supplier.create', 'supplier', supplier.supplier_id)
    db.session.commit()
    return jsonify(serial(supplier)), 201


@bp.put('/<int:supplier_id>')
@role_required('ADMIN')
def update(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        return jsonify(error='Supplier not found'), 404
    data = request.get_json(silent=True) or {}
    for key, limit in (('name', 100), ('phone', 15)):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
                return jsonify(error=f'Invalid {key}'), 400
            setattr(supplier, key, value.strip())
    if 'address' in data:
        if data['address'] is not None and not isinstance(data['address'], str):
            return jsonify(error='Invalid address'), 400
        supplier.address = data['address'].strip() if data['address'] else None
    record_audit(int(get_jwt_identity()), 'supplier.update', 'supplier', supplier_id)
    db.session.commit()
    return jsonify(serial(supplier))


@bp.delete('/<int:supplier_id>')
@role_required('ADMIN')
def deactivate(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        return jsonify(error='Supplier not found'), 404
    supplier.is_active = False
    record_audit(int(get_jwt_identity()), 'supplier.deactivate', 'supplier', supplier_id)
    db.session.commit()
    return jsonify(message='Supplier deactivated')


@bp.post('/<int:supplier_id>/purchases')
@role_required('ADMIN')
def create_purchase(supplier_id):
    key = (request.headers.get('Idempotency-Key') or '').strip()
    if not key or len(key) > 80:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    previous = SupplierPurchase.query.filter_by(supplier_id=supplier_id, idempotency_key=key).first()
    if previous:
        return jsonify({**_purchase_data(previous), 'idempotent_replay': True}), 200
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier or not supplier.is_active:
        return jsonify(error='Supplier not found'), 404
    data = request.get_json(silent=True) or {}
    items = data.get('items')
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        return jsonify(error='Purchase must contain between 1 and 100 items'), 400
    parsed = []
    seen = set()
    try:
        for item in items:
            product_id = int(item['product_id'])
            quantity, cost = Decimal(str(item['quantity'])), Decimal(str(item['unit_cost']))
            if (product_id in seen or not quantity.is_finite() or quantity <= 0
                    or quantity.as_tuple().exponent < -2 or not cost.is_finite() or cost < 0
                    or cost.as_tuple().exponent < -2):
                raise ValueError
            seen.add(product_id)
            parsed.append((product_id, quantity, cost))
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return jsonify(error='Invalid purchase items'), 400
    products = db.session.scalars(select(Product).where(
        Product.product_id.in_(sorted(seen))).order_by(Product.product_id).with_for_update()).all()
    by_id = {product.product_id: product for product in products}
    if len(by_id) != len(seen):
        return jsonify(error='One or more products were not found'), 404
    total = sum((qty * cost for _, qty, cost in parsed), Decimal('0')).quantize(CENT, rounding=ROUND_HALF_UP)
    purchase = SupplierPurchase(supplier_id=supplier_id, created_by_user_id=int(get_jwt_identity()),
                                idempotency_key=key, total_cost=total, status='RECEIVED')
    db.session.add(purchase)
    db.session.flush()
    for product_id, quantity, cost in parsed:
        product = by_id[product_id]
        item = SupplierPurchaseItem(purchase_id=purchase.purchase_id, product_id=product_id,
                                    quantity=quantity, unit_cost=cost)
        db.session.add(item)
        db.session.flush()
        receipt = StockReceipt(product_id=product_id, supplier_id=supplier_id,
                               purchase_id=purchase.purchase_id, quantity=quantity, unit_cost=cost)
        db.session.add(receipt)
        db.session.flush()
        add_stock(product, quantity, movement_type='RECEIPT', actor_user_id=int(get_jwt_identity()),
                  reference_type='supplier_purchase', reference_id=purchase.purchase_id)
    record_audit(int(get_jwt_identity()), 'supplier.purchase_receive', 'supplier_purchase', purchase.purchase_id,
                 {'total_cost': str(total)})
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        previous = SupplierPurchase.query.filter_by(supplier_id=supplier_id, idempotency_key=key).first()
        if previous:
            return jsonify({**_purchase_data(previous), 'idempotent_replay': True}), 200
        return jsonify(error='Purchase could not be recorded'), 409
    return jsonify(_purchase_data(purchase)), 201


@bp.get('/<int:supplier_id>/purchases')
@role_required('ADMIN')
def purchases(supplier_id):
    if not db.session.get(Supplier, supplier_id):
        return jsonify(error='Supplier not found'), 404
    rows = SupplierPurchase.query.filter_by(supplier_id=supplier_id).order_by(
        SupplierPurchase.received_at.desc()).limit(250).all()
    return jsonify([_purchase_data(purchase) for purchase in rows])
