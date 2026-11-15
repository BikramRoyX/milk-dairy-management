"""Create the first ADMIN user. Reads ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_NAME from the
environment (never hard-coded). Refuses to run if an ADMIN already exists. Not part of deploys."""
import os, sys
from app import app
from extensions import db
from models import User
from routes.auth import hash_password

email = os.getenv('ADMIN_EMAIL', '').strip().lower()
password = os.getenv('ADMIN_PASSWORD', '')
name = os.getenv('ADMIN_NAME', 'Administrator')
if '@' not in email or len(password) < 12:
    sys.exit('Set ADMIN_EMAIL and ADMIN_PASSWORD (min 12 chars) in the environment.')
with app.app_context():
    if User.query.filter_by(role='ADMIN').first():
        sys.exit('An ADMIN already exists; nothing changed.')
    if User.query.filter_by(email=email).first():
        sys.exit('That email is already registered.')
    db.session.add(User(name=name, email=email, password_hash=hash_password(password), role='ADMIN',
                        phone=os.getenv('ADMIN_PHONE', '0000000000'), address='Dairy office', area='Central'))
    db.session.commit()
    print('Admin created:', email)
