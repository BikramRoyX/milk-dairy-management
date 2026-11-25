from decimal import Decimal, InvalidOperation
import re
from urllib.parse import urlsplit

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import func, or_

from extensions import db
from models import Product, StockMovement
from services.audit import record_audit
from . import role_required

bp = Blueprint('products', __name__, url_prefix='/api/products')


def serialize(product, include_inventory=False):
    result = {'product_id': product.product_id, 'name': product.name,
              'description': product.description,
              'image_url': product.image_url,
              'price_per_unit': str(product.price_per_unit), 'unit': product.unit,
              'category': product.category, 'is_active': product.is_active,
              'available': product.is_active and product.stock_qty > 0}
    if include_inventory:
        result.update(stock_qty=str(product.stock_qty), reorder_level=str(product.reorder_level))
    return result


def _decimal(value, allow_zero=False):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError):
        return None
    if not number.is_finite() or number < 0 or (not allow_zero and number == 0) or number.as_tuple().exponent < -2:
        return None
    return number


def _product_fields(data, include_stock=False):
    try:
        name = data['name'].strip()
        unit = data['unit'].strip()
        category = data['category'].strip()
        price = _decimal(data['price_per_unit'])
    except (KeyError, AttributeError, TypeError):
        raise ValueError('Name, category, unit and valid price are required')
    if not name or len(name) > 100 or not unit or len(unit) > 20 or not category or len(category) > 50 or price is None:
        raise ValueError('Invalid name, category, unit or price')
    fields = {'name': name, 'unit': unit, 'category': category, 'price_per_unit': price}
    if 'description' in data:
        description = data.get('description')
        if description is not None and not isinstance(description, str):
            raise ValueError('Description must be text')
        description = (description or '').strip() or None
        if description and len(description) > 500:
            raise ValueError('Description must be at most 500 characters')
        fields['description'] = description
    if 'image_url' in data:
        raw_image_url = data.get('image_url')
        if raw_image_url is not None and not isinstance(raw_image_url, str):
            raise ValueError('Image URL must be a public HTTPS URL')
        image_url = (raw_image_url or '').strip() or None
        if image_url:
            if image_url.startswith('/products/'):
                valid_url = bool(re.fullmatch(r'/products/[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.(?:webp|png|jpe?g)', image_url, re.IGNORECASE))
            else:
                try:
                    parsed = urlsplit(image_url)
                    valid_url = (parsed.scheme == 'https' and bool(parsed.hostname)
                                 and parsed.username is None and parsed.password is None)
                except ValueError:
                    valid_url = False
            if not valid_url or len(image_url) > 500:
                raise ValueError('Use a public HTTPS image URL or a local /products image asset (up to 500 characters)')
        fields['image_url'] = image_url
    if 'reorder_level' in data:
        reorder = _decimal(data['reorder_level'], allow_zero=True)
        if reorder is None:
            raise ValueError('Invalid reorder level')
        fields['reorder_level'] = reorder
    if include_stock and 'stock_qty' in data:
        stock = _decimal(data['stock_qty'], allow_zero=True)
        if stock is None:
            raise ValueError('Invalid stock quantity')
        fields['stock_qty'] = stock
    return fields


@bp.get('/')
def listing():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return jsonify(error='Invalid pagination values'), 400
    query = Product.query.filter_by(is_active=True)
    category = request.args.get('category', '').strip()
    search = request.args.get('q', '').strip()
    if category:
        query = query.filter(Product.category == category[:50])
    if search:
        query = query.filter(or_(Product.name.ilike(f'%{search[:100]}%'),
                                 Product.category.ilike(f'%{search[:50]}%')))
    # Keep the public catalogue pagination SQL simple for MySQL-compatible TiDB.
    # Use a direct COUNT(column) plus LIMIT/OFFSET for MySQL-compatible TiDB.
    # Query.count() wraps the filtered selection in a derived table, which can
    # fail on some TiDB versions even though a direct COUNT works.
    total = query.order_by(None).with_entities(func.count(Product.product_id)).scalar() or 0
    items = query.order_by(Product.category, Product.name).offset((page - 1) * per_page).limit(per_page).all()
    pages = (total + per_page - 1) // per_page
    return jsonify(items=[serialize(product) for product in items], page=page,
                   per_page=per_page, total=total, pages=pages)


@bp.get('/categories')
def categories():
    values = db.session.query(Product.category).filter_by(is_active=True).distinct().order_by(Product.category).all()
    return jsonify([row[0] for row in values])


@bp.get('/all')
@role_required('ADMIN')
def all_products():
    return jsonify([serialize(product, include_inventory=True)
                    for product in Product.query.order_by(Product.name).all()])


@bp.get('/manage')
@role_required('ADMIN')
def manage_products():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return jsonify(error='Invalid pagination values'), 400
    query = Product.query
    search = request.args.get('q', '').strip()[:100]
    if search:
        query = query.filter(or_(Product.name.ilike(f'%{search}%'),
                                 Product.category.ilike(f'%{search}%')))
    result = query.order_by(Product.name, Product.product_id).paginate(
        page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize(product, include_inventory=True) for product in result.items],
                   page=page, per_page=per_page, total=result.total, pages=result.pages)


@bp.get('/<int:product_id>')
def get_product(product_id):
    product = Product.query.filter_by(product_id=product_id, is_active=True).first_or_404()
    return jsonify(serialize(product))


@bp.post('/')
@role_required('ADMIN')
def add():
    data = request.get_json(silent=True) or {}
    fields = _product_fields(data, include_stock=True)
    initial_stock = fields.pop('stock_qty', Decimal('0'))
    reorder_level = fields.pop('reorder_level', Decimal('0'))
    product = Product(**fields, stock_qty=initial_stock, reorder_level=reorder_level)
    db.session.add(product)
    db.session.flush()
    if initial_stock > 0:
        db.session.add(StockMovement(product_id=product.product_id,
                                     actor_user_id=int(get_jwt_identity()),
                                     movement_type='ADJUSTMENT', quantity_delta=initial_stock,
                                     stock_after=initial_stock, note='Initial stock'))
    record_audit(int(get_jwt_identity()), 'product.create', 'product', product.product_id)
    db.session.commit()
    return jsonify(serialize(product, include_inventory=True)), 201


@bp.put('/<int:product_id>')
@role_required('ADMIN')
def update(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify(error='Product not found'), 404
    data = request.get_json(silent=True) or {}
    if 'stock_qty' in data:
        return jsonify(error='Use the inventory adjustment endpoint to change stock'), 400
    fields = _product_fields(data)
    for key, value in fields.items():
        setattr(product, key, value)
    record_audit(int(get_jwt_identity()), 'product.update', 'product', product_id)
    db.session.commit()
    return jsonify(serialize(product, include_inventory=True))


@bp.patch('/<int:product_id>')
@role_required('ADMIN')
def patch_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify(error='Product not found'), 404
    data = request.get_json(silent=True) or {}
    if 'stock_qty' in data:
        return jsonify(error='Use the inventory adjustment endpoint to change stock'), 400
    candidate = {'name': data.get('name', product.name), 'unit': data.get('unit', product.unit),
                 'category': data.get('category', product.category),
                 'price_per_unit': data.get('price_per_unit', product.price_per_unit),
                 'reorder_level': data.get('reorder_level', product.reorder_level)}
    fields = _product_fields(candidate)
    for key, value in fields.items():
        setattr(product, key, value)
    if 'is_active' in data:
        if not isinstance(data['is_active'], bool):
            return jsonify(error='is_active must be a boolean'), 400
        product.is_active = data['is_active']
    record_audit(int(get_jwt_identity()), 'product.update', 'product', product_id)
    db.session.commit()
    return jsonify(serialize(product, include_inventory=True))


@bp.delete('/<int:product_id>')
@role_required('ADMIN')
def deactivate(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify(error='Product not found'), 404
    product.is_active = False
    record_audit(int(get_jwt_identity()), 'product.deactivate', 'product', product_id)
    db.session.commit()
    return jsonify(message='Product deactivated')
