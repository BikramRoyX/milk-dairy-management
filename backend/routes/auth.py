import re
import bcrypt
from datetime import timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token
from extensions import db
from models import User, DeliveryExec
from . import role_required

bp = Blueprint('auth', __name__, url_prefix='/api/auth')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password, hashed):
    return bcrypt.checkpw(password.encode(), hashed.encode())


@bp.post('/register')
def register():
    d = request.get_json(silent=True) or {}
    required = ('name', 'email', 'password', 'phone', 'address', 'area')
    if any(not str(d.get(k, '')).strip() for k in required):
        return jsonify(error='All fields are required'), 400
    email = str(d['email']).strip().lower()
    if not EMAIL_RE.match(email) or len(str(d['password'])) < 8:
        return jsonify(error='Invalid email or password (minimum 8 characters)'), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error='Email already registered'), 409
    user = User(name=d['name'].strip(), email=email, password_hash=hash_password(d['password']),
                role='CUSTOMER', phone=d['phone'].strip(), address=d['address'].strip(), area=d['area'].strip())
    db.session.add(user); db.session.commit()
    return jsonify(message='Registered', user_id=user.user_id), 201


@bp.post('/login')
def login():
    d = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=str(d.get('email', '')).strip().lower()).first()
    if not user or not check_password(str(d.get('password', '')), user.password_hash):
        return jsonify(error='Invalid credentials'), 401
    token = create_access_token(identity=str(user.user_id), additional_claims={'role': user.role},
                                expires_delta=timedelta(hours=8))
    return jsonify(access_token=token, role=user.role)


@bp.post('/staff')
@role_required('ADMIN')
def create_staff():
    d = request.get_json(silent=True) or {}
    required = ('name','email','password','phone','address','area','assigned_area')
    if any(not str(d.get(k, '')).strip() for k in required) or len(str(d.get('password',''))) < 8:
        return jsonify(error='All fields are required; password must be at least 8 characters'), 400
    email = d['email'].strip().lower()
    if User.query.filter_by(email=email).first(): return jsonify(error='Email already registered'), 409
    user = User(name=d['name'], email=email, password_hash=hash_password(d['password']), role='DELIVERY',
                phone=d['phone'], address=d['address'], area=d['area'])
    db.session.add(user); db.session.flush()
    db.session.add(DeliveryExec(user_id=user.user_id, assigned_area=d['assigned_area'], vehicle_number=d.get('vehicle_number')))
    db.session.commit()
    return jsonify(message='Executive created', user_id=user.user_id), 201
