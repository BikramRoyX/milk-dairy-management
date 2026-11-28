import hashlib
import hmac
import ipaddress
import re
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import bcrypt
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import (create_access_token, get_jwt, get_jwt_identity,
                                jwt_required)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import (CustomerAddress, DeliveryExec, LoginAttempt, PasswordResetToken,
                    RevokedToken, User)
from services.audit import record_audit
from services.notifications import send_email
from . import role_required

bp = Blueprint('auth', __name__, url_prefix='/api/auth')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
GENERIC_RESET_MESSAGE = (
    'If an active account matches and email recovery is configured, a secure reset link will be sent. '
    'If you do not receive one, contact your dairy administrator.'
)


def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('ascii')


def check_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('ascii'))
    except (ValueError, TypeError):
        return False


def _password_is_valid(value):
    return isinstance(value, str) and 8 <= len(value) <= 72 and len(value.encode('utf-8')) <= 72


def _admin_registration_key():
    value = current_app.config.get('ADMIN_REGISTRATION_KEY')
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    lowered = normalized.lower()
    if (len(normalized) < 32 or lowered in {'change-me', 'changeme', 'secret'}
            or lowered.startswith('replace-with-') or 'placeholder' in lowered):
        return None
    for secret_name in ('JWT_SECRET_KEY', 'QR_SECRET'):
        other_secret = current_app.config.get(secret_name)
        if isinstance(other_secret, str) and normalized == other_secret.strip():
            return None
    return normalized


def _serialize_user(user):
    return {'user_id': user.user_id, 'name': user.name, 'email': user.email,
            'role': user.role, 'phone': user.phone, 'area': user.area,
            'business_name': user.business_name, 'is_active': user.is_active}


def _issue_token(user):
    token = create_access_token(
        identity=str(user.user_id),
        additional_claims={'role': user.role, 'auth_version': user.auth_version},
        expires_delta=timedelta(seconds=current_app.config['JWT_ACCESS_TOKEN_EXPIRES']),
    )
    return token


def _client_ip():
    address = request.remote_addr or 'unknown'
    if current_app.config.get('APP_ENV') == 'production':
        # Render routes public requests through Cloudflare, which supplies this header.
        # Never trust arbitrary X-Forwarded-For input from the caller.
        forwarded_address = request.headers.get('CF-Connecting-IP', '').strip()
        try:
            address = str(ipaddress.ip_address(forwarded_address))
        except ValueError:
            pass
    return address


def _consume_public_limit(bucket_name, limit):
    """Consume one bounded public-auth attempt without storing a plain IP/email."""
    address = _client_ip()
    subject = f'{bucket_name}:{address}'
    bucket_key = hashlib.sha256(subject.encode('utf-8')).hexdigest()
    now = datetime.now(timezone.utc)
    window = timedelta(seconds=current_app.config.get('LOGIN_WINDOW_SECONDS', 900))
    bucket = db.session.scalar(select(LoginAttempt).where(
        LoginAttempt.subject_hash == bucket_key).with_for_update())
    if bucket and now - bucket.window_started_at < window and bucket.attempt_count >= limit:
        retry_after = max(1, int((bucket.window_started_at + window - now).total_seconds()))
        db.session.rollback()
        response = jsonify(error='Too many requests. Try again later.')
        response.headers['Retry-After'] = str(retry_after)
        return response
    if bucket is None:
        bucket = LoginAttempt(subject_hash=bucket_key, window_started_at=now, attempt_count=0)
        db.session.add(bucket)
        db.session.flush()
    elif now - bucket.window_started_at >= window:
        bucket.window_started_at = now
        bucket.attempt_count = 0
    bucket.attempt_count += 1
    db.session.commit()
    return None


@bp.post('/register')
def register():
    limited = _consume_public_limit(
        'registration', current_app.config.get('REGISTER_MAX_ATTEMPTS', 5))
    if limited:
        return limited, 429
    data = request.get_json(silent=True) or {}
    fields = ('name', 'email', 'password', 'phone', 'address', 'area')
    if any(not isinstance(data.get(key), str) or not data[key].strip() for key in fields):
        return jsonify(error='All fields are required'), 400
    role = data.get('role', 'CUSTOMER')
    if not isinstance(role, str) or role not in {'CUSTOMER', 'ADMIN'}:
        return jsonify(
            error='Public registration is available for customers and key-authorized administrators only'
        ), 400
    if role == 'ADMIN':
        business_name = data.get('business_name')
        if (not isinstance(business_name, str) or not business_name.strip()
                or len(business_name.strip()) > 120):
            return jsonify(error='Enter a valid business name'), 400
        registration_key = _admin_registration_key()
        if registration_key is None:
            return jsonify(
                error='Administrator self-registration is not enabled. Contact the deployment owner.'
            ), 503
        submitted_key = data.get('admin_registration_key')
        if not isinstance(submitted_key, str) or not hmac.compare_digest(
                registration_key.encode('utf-8'), submitted_key.strip().encode('utf-8')):
            return jsonify(error='Invalid administrator registration key'), 403
    email = data['email'].strip().lower()
    name, phone, address, area = (data[key].strip() for key in ('name', 'phone', 'address', 'area'))
    password = data['password']
    if (not EMAIL_RE.fullmatch(email) or len(email) > 150 or len(name) > 100
            or len(phone) > 15 or len(area) > 60 or not _password_is_valid(password)):
        return jsonify(error='Invalid registration details'), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error='Email already registered'), 409
    user = User(name=name, email=email, password_hash=hash_password(password), role=role,
                phone=phone, address=address, area=area,
                business_name=(data['business_name'].strip() if role == 'ADMIN' else None))
    try:
        db.session.add(user)
        db.session.flush()
        if role == 'CUSTOMER':
            db.session.add(CustomerAddress(user_id=user.user_id, label='Home', address=address,
                                           area=area, phone=phone, is_default=True))
        record_audit(user.user_id, 'auth.register', 'user', user.user_id)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error='Email already registered'), 409
    message = (
        'Administrator account created. Sign in to open the admin workspace.'
        if role == 'ADMIN' else 'Registered'
    )
    return jsonify(message=message, user_id=user.user_id, role=role,
                   pending_approval=False), 201


@bp.post('/signup')
def signup():
    """Create a new customer or administrator account.

    Accepts {name, email, phone, password, role, admin_key?}.
    Role values: customer, admin/administrator, delivery/delivery_executive.
    Administrator registration requires ADMIN_REGISTRATION_KEY.
    """
    limited = _consume_public_limit(
        'registration', current_app.config.get('REGISTER_MAX_ATTEMPTS', 5))
    if limited:
        return limited, 429
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip().lower()
    phone = str(data.get('phone', '')).strip()
    password = data.get('password')
    raw_role = str(data.get('role', 'customer')).strip().lower()
    admin_key = data.get('admin_key')

    role_map = {'customer': 'CUSTOMER', 'admin': 'ADMIN', 'administrator': 'ADMIN',
                'delivery': 'DELIVERY', 'delivery_executive': 'DELIVERY'}
    role = role_map.get(raw_role)
    if role is None:
        return jsonify(error='Invalid account role. Choose Customer, Dairy Administrator, or Delivery Executive.'), 400
    if role == 'DELIVERY':
        return jsonify(error='Delivery executive accounts are created by a dairy administrator.'), 400
    if not name or len(name) > 100:
        return jsonify(error='Enter a valid full name.'), 400
    if not EMAIL_RE.fullmatch(email) or len(email) > 150:
        return jsonify(error='Enter a valid email address.'), 400
    if not phone or len(phone) > 15:
        return jsonify(error='Enter a valid mobile number.'), 400
    if not _password_is_valid(password):
        return jsonify(error='Password must be between 8 and 72 characters.'), 400
    if role == 'ADMIN':
        registration_key = _admin_registration_key()
        if registration_key is None:
            return jsonify(
                error='Admin registration is not configured on the server.'
            ), 500
        if not isinstance(admin_key, str) or not hmac.compare_digest(
                registration_key.encode('utf-8'), str(admin_key).strip().encode('utf-8')):
            return jsonify(error='Invalid Administrator Key. Access denied.'), 403
        business_name = str(data.get('business_name', name)).strip()[:120]
        if not business_name:
            return jsonify(error='Enter a business name.'), 400
    else:
        business_name = None
    if User.query.filter_by(email=email).first():
        return jsonify(error='An account with this email already exists.'), 409
    area = str(data.get('area', '')).strip()[:60] or 'General'
    address = str(data.get('address', '')).strip()[:2000] or 'Not provided'
    user = User(name=name, email=email, password_hash=hash_password(password),
                role=role, phone=phone, address=address, area=area,
                business_name=business_name)
    try:
        db.session.add(user)
        db.session.flush()
        if role == 'CUSTOMER':
            db.session.add(CustomerAddress(user_id=user.user_id, label='Home',
                                           address=address, area=area, phone=phone,
                                           is_default=True))
        record_audit(user.user_id, 'auth.signup', 'user', user.user_id)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error='An account with this email already exists.'), 409
    token = _issue_token(user)
    return jsonify(message='Account created successfully',
                   access_token=token, role=user.role,
                   user=_serialize_user(user)), 201


def _login_bucket(email):
    return hashlib.sha256(f'{email}:{_client_ip()}'.encode('utf-8')).hexdigest()


@bp.post('/login')
def login():
    limited = _consume_public_limit(
        'login-ip', current_app.config.get('LOGIN_IP_MAX_ATTEMPTS', 25))
    if limited:
        return limited, 429
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    password = data.get('password')
    requested_portal = data.get('portal')
    if (not email or not isinstance(password, str)
            or (requested_portal is not None
                and (not isinstance(requested_portal, str)
                     or requested_portal not in {'ADMIN', 'CUSTOMER', 'DELIVERY'}))):
        return jsonify(error='Invalid credentials'), 401
    now = datetime.now(timezone.utc)
    bucket_key = _login_bucket(email)
    bucket = db.session.scalar(select(LoginAttempt).where(
        LoginAttempt.subject_hash == bucket_key).with_for_update())
    window = timedelta(seconds=current_app.config.get('LOGIN_WINDOW_SECONDS', 900))
    if bucket and now - bucket.window_started_at < window and bucket.attempt_count >= current_app.config['LOGIN_MAX_ATTEMPTS']:
        retry_after = max(1, int((bucket.window_started_at + window - now).total_seconds()))
        response = jsonify(error='Too many login attempts. Try again later.')
        response.headers['Retry-After'] = str(retry_after)
        db.session.rollback()
        return response, 429
    if bucket is None:
        bucket = LoginAttempt(subject_hash=bucket_key, window_started_at=now, attempt_count=0)
        db.session.add(bucket)
        db.session.flush()
    elif now - bucket.window_started_at >= window:
        bucket.window_started_at = now
        bucket.attempt_count = 0
    bucket.attempt_count += 1
    user = User.query.filter_by(email=email).first()
    if not user or not user.is_active or not check_password(password, user.password_hash):
        db.session.commit()
        return jsonify(error='Invalid credentials'), 401
    if requested_portal and user.role != requested_portal:
        # A valid account cannot use the wrong portal to obtain a token.
        # Keep the attempt in the rate-limit bucket and use the same public error.
        db.session.commit()
        return jsonify(error='Invalid credentials'), 401
    db.session.delete(bucket)
    record_audit(user.user_id, 'auth.login', 'user', user.user_id)
    db.session.commit()
    return jsonify(access_token=_issue_token(user), role=user.role, user=_serialize_user(user))


@bp.post('/logout')
@jwt_required()
def logout():
    claims = get_jwt()
    user_id = int(get_jwt_identity())
    if db.session.get(RevokedToken, claims['jti']) is None:
        expires_at = datetime.fromtimestamp(claims['exp'], tz=timezone.utc)
        db.session.add(RevokedToken(jti=claims['jti'], user_id=user_id, expires_at=expires_at))
        record_audit(user_id, 'auth.logout', 'token', claims['jti'])
        db.session.commit()
    return jsonify(message='Logged out')


@bp.post('/password-reset/request')
def request_password_reset():
    limited = _consume_public_limit(
        'password-reset', current_app.config.get('PASSWORD_RESET_MAX_ATTEMPTS', 5))
    if limited:
        return limited, 429
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    user = User.query.filter_by(email=email, is_active=True).first() if EMAIL_RE.fullmatch(email) else None
    if user and current_app.config.get('SMTP_HOST'):
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode('ascii')).hexdigest()
        now = datetime.now(timezone.utc)
        db.session.add(PasswordResetToken(
            user_id=user.user_id, token_hash=token_hash,
            expires_at=now + timedelta(minutes=current_app.config.get('PASSWORD_RESET_MINUTES', 30)),
        ))
        db.session.flush()
        try:
            frontend_origin = str(current_app.config.get('FRONTEND_ORIGIN', '')).split(',')[0].strip().rstrip('/')
            if not frontend_origin.startswith('https://') and current_app.config.get('APP_ENV') in ('staging', 'production'):
                raise ValueError('A secure frontend origin is required for password reset links')
            reset_link = (f'{frontend_origin}/login#reset_token={raw_token}'
                          f'&email={quote(user.email, safe="")}')
            send_email(user.email, 'MilkRoute password reset',
                       f'Open this one-time link to choose a new password:\n{reset_link}\n'
                       f'The link expires in {current_app.config.get("PASSWORD_RESET_MINUTES", 30)} minutes. '
                       'If you did not request this change, ignore this email.')
        except Exception:
            db.session.rollback()
            current_app.logger.exception('Password reset email delivery failed')
            # Keep the public response identical for known and unknown accounts.
            return jsonify(message=GENERIC_RESET_MESSAGE), 202
        record_audit(user.user_id, 'auth.password_reset_requested', 'user', user.user_id)
        db.session.commit()
    return jsonify(message=GENERIC_RESET_MESSAGE), 202


@bp.post('/password-reset/confirm')
def confirm_password_reset():
    data = request.get_json(silent=True) or {}
    token = data.get('token')
    password = data.get('password')
    if not isinstance(token, str) or not token or not _password_is_valid(password):
        return jsonify(error='A valid reset token and password are required'), 400
    token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
    reset = db.session.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == token_hash).with_for_update())
    now = datetime.now(timezone.utc)
    if not reset or reset.used_at or reset.expires_at <= now:
        return jsonify(error='Reset token is invalid or expired'), 400
    user = db.session.get(User, reset.user_id)
    if not user or not user.is_active:
        return jsonify(error='Reset token is invalid or expired'), 400
    user.password_hash = hash_password(password)
    user.auth_version += 1
    reset.used_at = now
    record_audit(user.user_id, 'auth.password_reset', 'user', user.user_id)
    db.session.commit()
    return jsonify(message='Password updated. Please log in again.')


@bp.post('/staff')
@role_required('ADMIN')
def create_staff():
    data = request.get_json(silent=True) or {}
    required = ('name', 'email', 'password', 'phone', 'address', 'area', 'assigned_area')
    if any(not isinstance(data.get(key), str) or not data[key].strip() for key in required):
        return jsonify(error='All fields are required'), 400
    email = data['email'].strip().lower()
    if (not EMAIL_RE.fullmatch(email) or len(email) > 150 or len(data['name'].strip()) > 100
            or len(data['phone'].strip()) > 15 or len(data['area'].strip()) > 60
            or len(data['assigned_area'].strip()) > 60 or not _password_is_valid(data['password'])):
        return jsonify(error='Invalid staff details'), 400
    vehicle_number = data.get('vehicle_number')
    if vehicle_number is not None and (
            not isinstance(vehicle_number, str) or len(vehicle_number.strip()) > 20):
        return jsonify(error='Invalid vehicle number'), 400
    vehicle_number = vehicle_number.strip() or None if vehicle_number is not None else None
    if User.query.filter_by(email=email).first():
        return jsonify(error='Email already registered'), 409
    user = User(name=data['name'].strip(), email=email,
                password_hash=hash_password(data['password']), role='DELIVERY',
                phone=data['phone'].strip(), address=data['address'].strip(),
                area=data['area'].strip())
    db.session.add(user)
    db.session.flush()
    executive = DeliveryExec(user_id=user.user_id, assigned_area=data['assigned_area'].strip(),
                             vehicle_number=vehicle_number)
    db.session.add(executive)
    record_audit(int(get_jwt_identity()), 'staff.create', 'user', user.user_id)
    db.session.commit()
    return jsonify(message='Executive created', user_id=user.user_id, exec_id=executive.exec_id), 201


@bp.get('/staff')
@role_required('ADMIN')
def list_staff():
    rows = (db.session.query(User, DeliveryExec).join(DeliveryExec, DeliveryExec.user_id == User.user_id)
            .order_by(User.name, User.user_id).all())
    return jsonify([{'user_id': user.user_id, 'exec_id': executive.exec_id, 'name': user.name,
                     'email': user.email, 'phone': user.phone, 'area': executive.assigned_area,
                     'vehicle_number': executive.vehicle_number, 'is_active': user.is_active and executive.is_active}
                    for user, executive in rows])


@bp.patch('/staff/<int:user_id>')
@role_required('ADMIN')
def update_staff(user_id):
    user = User.query.filter_by(user_id=user_id, role='DELIVERY').first()
    executive = DeliveryExec.query.filter_by(user_id=user_id).first()
    if not user or not executive:
        return jsonify(error='Delivery executive not found'), 404
    data = request.get_json(silent=True) or {}
    if 'assigned_area' in data:
        value = data['assigned_area']
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > 60:
            return jsonify(error='Invalid assigned_area'), 400
        executive.assigned_area = value.strip()
    if 'vehicle_number' in data:
        value = data['vehicle_number']
        if value is not None and (not isinstance(value, str) or len(value.strip()) > 20):
            return jsonify(error='Invalid vehicle_number'), 400
        executive.vehicle_number = value.strip() or None if value is not None else None
    if 'is_active' in data:
        if not isinstance(data['is_active'], bool):
            return jsonify(error='is_active must be a boolean'), 400
        if user.is_active != data['is_active']:
            user.is_active = data['is_active']
            user.auth_version += 1
        executive.is_active = data['is_active']
    record_audit(int(get_jwt_identity()), 'staff.update', 'user', user_id)
    db.session.commit()
    return jsonify(message='Delivery executive updated', user_id=user_id,
                   exec_id=executive.exec_id, is_active=user.is_active and executive.is_active)
