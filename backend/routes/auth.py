import hashlib
import re
import smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token
from sqlalchemy import func
from extensions import db
from models import User, DeliveryExec, LoginAttempt, PasswordReset
from . import role_required

bp = Blueprint('auth', __name__, url_prefix='/api/auth')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def hash_password(password):
    import bcrypt
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password, hashed):
    import bcrypt
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except (ValueError, TypeError):
        return False


def _serializer():
    secret = current_app.config.get('SECRET_KEY') or current_app.config.get('JWT_SECRET_KEY')
    if not secret:
        raise RuntimeError('SECRET_KEY is required for password reset tokens')
    return URLSafeTimedSerializer(secret, salt='dairy-password-reset-v1')


def _send_reset_email(user, token):
    host = current_app.config.get('SMTP_HOST')
    sender = current_app.config.get('SMTP_FROM')
    if not host or not sender:
        current_app.logger.warning('Password reset requested but SMTP is not configured')
        return False
    message = EmailMessage()
    message['Subject'] = 'DairyFlow password reset'
    message['From'] = sender
    message['To'] = user.email
    message.set_content('Use this one-time token to reset your DairyFlow password:\n\n'
                        + token + '\n\nIt expires in 30 minutes. If you did not request this, ignore this message.')
    with smtplib.SMTP(host, current_app.config.get('SMTP_PORT', 587), timeout=10) as smtp:
        smtp.starttls()
        username = current_app.config.get('SMTP_USER')
        password = current_app.config.get('SMTP_PASS')
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)
    return True


def _record_failed_login(email, remote_addr):
    now = datetime.utcnow()
    cutoff = now - timedelta(minutes=current_app.config['LOGIN_ATTEMPT_WINDOW_MINUTES'])
    db.session.add(LoginAttempt(email=email[:150], remote_addr=(remote_addr or 'unknown')[:64], attempted_at=now))
    db.session.query(LoginAttempt).filter(LoginAttempt.attempted_at < cutoff).delete(synchronize_session=False)
    db.session.commit()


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
    db.session.add(user)
    db.session.commit()
    return jsonify(message='Registered', user_id=user.user_id), 201


@bp.post('/login')
def login():
    d = request.get_json(silent=True) or {}
    email = str(d.get('email', '')).strip().lower()[:150]
    remote_addr = (request.remote_addr or 'unknown')[:64]
    cutoff = datetime.utcnow() - timedelta(minutes=current_app.config['LOGIN_ATTEMPT_WINDOW_MINUTES'])
    attempts = LoginAttempt.query.filter(LoginAttempt.email == email,
        LoginAttempt.remote_addr == remote_addr, LoginAttempt.attempted_at >= cutoff).count()
    if attempts >= current_app.config['LOGIN_ATTEMPT_LIMIT']:
        return jsonify(error='Too many login attempts. Try again later.'), 429
    user = User.query.filter_by(email=email).first()
    if not user or not check_password(str(d.get('password', '')), user.password_hash):
        _record_failed_login(email, remote_addr)
        return jsonify(error='Invalid credentials'), 401
    LoginAttempt.query.filter_by(email=email, remote_addr=remote_addr).delete()
    db.session.commit()
    token = create_access_token(identity=str(user.user_id), additional_claims={'role': user.role},
                                expires_delta=timedelta(hours=8))
    return jsonify(access_token=token, role=user.role)


@bp.post('/password-reset/request')
def request_password_reset():
    d = request.get_json(silent=True) or {}
    email = str(d.get('email', '')).strip().lower()
    generic = {'message': 'If the account exists, password reset instructions will be sent.'}
    user = User.query.filter_by(email=email).first() if EMAIL_RE.match(email) else None
    if user:
        token = _serializer().dumps({'user_id': user.user_id, 'nonce': datetime.utcnow().timestamp()})
        reset = PasswordReset(user_id=user.user_id, token_hash=hashlib.sha256(token.encode()).hexdigest(),
                              expires_at=datetime.utcnow() + timedelta(seconds=current_app.config['PASSWORD_RESET_TTL_SECONDS']))
        db.session.add(reset)
        db.session.commit()
        try:
            _send_reset_email(user, token)
        except (OSError, smtplib.SMTPException):
            current_app.logger.exception('Password reset email delivery failed')
    return jsonify(generic), 202


@bp.post('/password-reset/confirm')
def confirm_password_reset():
    d = request.get_json(silent=True) or {}
    token, password = str(d.get('token', '')), str(d.get('password', ''))
    if len(password) < 8:
        return jsonify(error='Password must be at least 8 characters'), 400
    try:
        payload = _serializer().loads(token, max_age=current_app.config['PASSWORD_RESET_TTL_SECONDS'])
    except (BadSignature, SignatureExpired):
        return jsonify(error='Invalid or expired reset token'), 400
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    reset = PasswordReset.query.filter_by(user_id=payload.get('user_id'), token_hash=token_hash).first()
    if not reset or reset.used_at or reset.expires_at < datetime.utcnow():
        return jsonify(error='Invalid or expired reset token'), 400
    user = db.session.get(User, reset.user_id)
    if not user:
        return jsonify(error='Invalid or expired reset token'), 400
    user.password_hash = hash_password(password)
    reset.used_at = datetime.utcnow()
    db.session.commit()
    return jsonify(message='Password updated')


@bp.post('/staff')
@role_required('ADMIN')
def create_staff():
    d = request.get_json(silent=True) or {}
    required = ('name', 'email', 'password', 'phone', 'address', 'area', 'assigned_area')
    if any(not str(d.get(k, '')).strip() for k in required) or len(str(d.get('password', ''))) < 8:
        return jsonify(error='All fields are required; password must be at least 8 characters'), 400
    email = d['email'].strip().lower()
    if not EMAIL_RE.match(email):
        return jsonify(error='Invalid email'), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error='Email already registered'), 409
    user = User(name=d['name'].strip(), email=email, password_hash=hash_password(d['password']), role='DELIVERY',
                phone=d['phone'].strip(), address=d['address'].strip(), area=d['area'].strip())
    db.session.add(user)
    db.session.flush()
    db.session.add(DeliveryExec(user_id=user.user_id, assigned_area=d['assigned_area'].strip(),
                                vehicle_number=d.get('vehicle_number')))
    db.session.commit()
    return jsonify(message='Executive created', user_id=user.user_id), 201
