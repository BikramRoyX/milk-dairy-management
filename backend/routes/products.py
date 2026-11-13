from flask import Blueprint, request, jsonify
from decimal import Decimal, InvalidOperation
from extensions import db
from models import Product
from . import role_required
bp = Blueprint('products', __name__, url_prefix='/api/products')


def serialize(p):
    return dict(product_id=p.product_id,name=p.name,price_per_unit=str(p.price_per_unit),unit=p.unit,category=p.category,
                stock_qty=str(p.stock_qty),reorder_level=str(p.reorder_level),is_active=p.is_active)


def parse(d):
    try:
        result=dict(name=str(d['name']).strip(),price_per_unit=Decimal(str(d['price_per_unit'])),unit=str(d['unit']).strip(),
                    category=str(d['category']).strip(),stock_qty=Decimal(str(d.get('stock_qty',0))),
                    reorder_level=Decimal(str(d.get('reorder_level',0))))
    except (KeyError, InvalidOperation, TypeError): raise ValueError('Invalid or missing product fields')
    if not result['name'] or not result['unit'] or not result['category'] or result['price_per_unit'] <= 0 or result['stock_qty'] < 0 or result['reorder_level'] < 0:
        raise ValueError('Price must be positive, stock and reorder level not negative')
    return result

@bp.get('/')
def listing(): return jsonify([serialize(p) for p in Product.query.filter_by(is_active=True).order_by(Product.category,Product.name).all()])
@bp.get('/all')
@role_required('ADMIN')
def all_products(): return jsonify([serialize(p) for p in Product.query.order_by(Product.name).all()])
@bp.post('/')
@role_required('ADMIN')
def add():
    p=Product(**parse(request.get_json(silent=True) or {})); db.session.add(p); db.session.commit(); return jsonify(serialize(p)),201
@bp.put('/<int:product_id>')
@role_required('ADMIN')
def update(product_id):
    p=db.get_or_404(Product,product_id)
    for k,v in parse(request.get_json(silent=True) or {}).items(): setattr(p,k,v)
    db.session.commit(); return jsonify(serialize(p))
@bp.delete('/<int:product_id>')
@role_required('ADMIN')
def deactivate(product_id):
    p=db.get_or_404(Product,product_id); p.is_active=False; db.session.commit(); return jsonify(message='Product deactivated')
