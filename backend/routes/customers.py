from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import or_

from extensions import db
from models import CustomerAddress, User
from services.audit import record_audit
from . import role_required
from .auth import EMAIL_RE, _password_is_valid, hash_password

bp = Blueprint('customers', __name__, url_prefix='/api/customers')


def _serialize_address(address):
    return {'address_id': address.address_id, 'label': address.label,
            'address': address.address, 'area': address.area, 'phone': address.phone,
            'is_default': address.is_default}


def _serialize_customer(user):
    return {'user_id': user.user_id, 'name': user.name, 'email': user.email,
            'phone': user.phone, 'address': user.address, 'area': user.area,
            'is_active': user.is_active, 'created_at': user.created_at.isoformat()}


def _positive_pagination():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return None
    return page, per_page


@bp.get('/')
@role_required('ADMIN')
def listing():
    pagination = _positive_pagination()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = User.query.filter_by(role='CUSTOMER')
    search = request.args.get('q', '').strip()
    if search:
        like = f'%{search[:100]}%'
        query = query.filter(or_(User.name.ilike(like), User.email.ilike(like), User.phone.ilike(like)))
    result = query.order_by(User.name, User.user_id).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(items=[_serialize_customer(user) for user in result.items], page=page,
                   per_page=per_page, total=result.total, pages=result.pages)


@bp.post('/')
@role_required('ADMIN')
def create():
    data = request.get_json(silent=True) or {}
    required = ('name', 'email', 'password', 'phone', 'address', 'area')
    if any(not isinstance(data.get(key), str) or not data[key].strip() for key in required):
        return jsonify(error='All fields are required'), 400
    email = data['email'].strip().lower()
    name, phone, address, area = (data[key].strip() for key in ('name', 'phone', 'address', 'area'))
    if not EMAIL_RE.fullmatch(email) or len(email) > 150 or len(name) > 100 or len(phone) > 15 or len(area) > 60 or not _password_is_valid(data['password']):
        return jsonify(error='Invalid customer details'), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error='Email already registered'), 409
    user = User(name=name, email=email, password_hash=hash_password(data['password']),
                role='CUSTOMER', phone=phone, address=address, area=area)
    db.session.add(user)
    db.session.flush()
    db.session.add(CustomerAddress(user_id=user.user_id, label='Home', address=address,
                                   area=area, phone=phone, is_default=True))
    record_audit(int(get_jwt_identity()), 'customer.create', 'user', user.user_id)
    db.session.commit()
    return jsonify(_serialize_customer(user)), 201


@bp.get('/me')
@role_required('CUSTOMER')
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    return jsonify({**_serialize_customer(user), 'addresses': [_serialize_address(row) for row in
                   CustomerAddress.query.filter_by(user_id=user.user_id, is_active=True).order_by(
                       CustomerAddress.is_default.desc(), CustomerAddress.address_id).all()]})


@bp.put('/me')
@role_required('CUSTOMER')
def update_me():
    data = request.get_json(silent=True) or {}
    user = db.session.get(User, int(get_jwt_identity()))
    for key, maximum in (('name', 100), ('phone', 15), ('area', 60)):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
                return jsonify(error=f'Invalid {key}'), 400
            setattr(user, key, value.strip())
    if 'address' in data:
        value = data['address']
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > 2000:
            return jsonify(error='Invalid address'), 400
        user.address = value.strip()
    default = CustomerAddress.query.filter_by(user_id=user.user_id, is_default=True, is_active=True).first()
    if default:
        default.address = user.address
        default.area = user.area
        default.phone = user.phone
    record_audit(user.user_id, 'customer.profile_update', 'user', user.user_id)
    db.session.commit()
    return jsonify(_serialize_customer(user))


@bp.get('/<int:user_id>')
@role_required('ADMIN')
def get_customer(user_id):
    user = User.query.filter_by(user_id=user_id, role='CUSTOMER').first_or_404()
    return jsonify({**_serialize_customer(user), 'addresses': [_serialize_address(row) for row in
                   CustomerAddress.query.filter_by(user_id=user.user_id, is_active=True).all()]})


@bp.patch('/<int:user_id>')
@role_required('ADMIN')
def update_customer(user_id):
    user = User.query.filter_by(user_id=user_id, role='CUSTOMER').first_or_404()
    data = request.get_json(silent=True) or {}
    for key, maximum in (('name', 100), ('phone', 15), ('area', 60), ('address', 2000)):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
                return jsonify(error=f'Invalid {key}'), 400
            setattr(user, key, value.strip())
    if 'is_active' in data:
        if not isinstance(data['is_active'], bool):
            return jsonify(error='is_active must be a boolean'), 400
        if user.is_active != data['is_active']:
            user.is_active = data['is_active']
            user.auth_version += 1
    default = CustomerAddress.query.filter_by(user_id=user.user_id, is_default=True, is_active=True).first()
    if default:
        default.address, default.area, default.phone = user.address, user.area, user.phone
    record_audit(int(get_jwt_identity()), 'customer.update', 'user', user.user_id,
                 {'is_active': user.is_active})
    db.session.commit()
    return jsonify(_serialize_customer(user))


@bp.get('/me/addresses')
@role_required('CUSTOMER')
def addresses():
    user_id = int(get_jwt_identity())
    rows = CustomerAddress.query.filter_by(user_id=user_id, is_active=True).order_by(
        CustomerAddress.is_default.desc(), CustomerAddress.address_id).all()
    return jsonify([_serialize_address(row) for row in rows])


@bp.post('/me/addresses')
@role_required('CUSTOMER')
def add_address():
    data = request.get_json(silent=True) or {}
    fields = ('label', 'address', 'area', 'phone')
    if any(not isinstance(data.get(key), str) or not data[key].strip() for key in fields):
        return jsonify(error='Label, address, area and phone are required'), 400
    if len(data['label'].strip()) > 40 or len(data['area'].strip()) > 60 or len(data['phone'].strip()) > 15:
        return jsonify(error='One or more address fields are too long'), 400
    user_id = int(get_jwt_identity())
    make_default = bool(data.get('is_default', False))
    if make_default:
        CustomerAddress.query.filter_by(user_id=user_id, is_active=True).update({'is_default': False})
    row = CustomerAddress(user_id=user_id, label=data['label'].strip(), address=data['address'].strip(),
                          area=data['area'].strip(), phone=data['phone'].strip(), is_default=make_default)
    db.session.add(row)
    db.session.flush()
    if make_default:
        user = db.session.get(User, user_id)
        user.address, user.area, user.phone = row.address, row.area, row.phone
    record_audit(user_id, 'customer.address_create', 'customer_address', row.address_id)
    db.session.commit()
    return jsonify(_serialize_address(row)), 201


@bp.patch('/me/addresses/<int:address_id>')
@role_required('CUSTOMER')
def update_address(address_id):
    user_id = int(get_jwt_identity())
    row = CustomerAddress.query.filter_by(address_id=address_id, user_id=user_id, is_active=True).first_or_404()
    data = request.get_json(silent=True) or {}
    for key, maximum in (('label', 40), ('area', 60), ('phone', 15), ('address', 2000)):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
                return jsonify(error=f'Invalid {key}'), 400
            setattr(row, key, value.strip())
    if data.get('is_default') is True:
        CustomerAddress.query.filter(CustomerAddress.user_id == user_id,
                                     CustomerAddress.address_id != row.address_id,
                                     CustomerAddress.is_active.is_(True)).update({'is_default': False})
        row.is_default = True
    if row.is_default:
        user = db.session.get(User, user_id)
        user.address, user.area, user.phone = row.address, row.area, row.phone
    record_audit(user_id, 'customer.address_update', 'customer_address', row.address_id)
    db.session.commit()
    return jsonify(_serialize_address(row))


@bp.delete('/me/addresses/<int:address_id>')
@role_required('CUSTOMER')
def deactivate_address(address_id):
    user_id = int(get_jwt_identity())
    row = CustomerAddress.query.filter_by(address_id=address_id, user_id=user_id, is_active=True).first_or_404()
    if row.is_default:
        return jsonify(error='Set another default address before removing this one'), 409
    row.is_active = False
    db.session.commit()
    return jsonify(message='Address removed')
