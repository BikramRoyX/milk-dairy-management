"""Interactively create the first administrator in a migrated MySQL database.

Run only from an authenticated provider shell after staging migrations succeed.
This is deliberately not an HTTP endpoint and never prints the password.
"""
import getpass
import hashlib
import re

from flask import current_app
from sqlalchemy import select, text

from app import app
from extensions import db
from models import User
from routes.auth import _password_is_valid, hash_password
from services.audit import record_audit


EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def bootstrap_admin():
    if current_app.config.get('APP_ENV') != 'production':
        raise RuntimeError('Refusing bootstrap: APP_ENV must be production.')
    if db.engine.dialect.name != 'mysql':
        raise RuntimeError('Refusing bootstrap: the target database must be MySQL 8 or MySQL-compatible TiDB.')

    print('This creates the first Milkroute administrator in the currently configured database.')
    print('Confirm the service and database are the intended isolated staging environment.')
    if input('Type CREATE FIRST ADMIN to continue: ').strip() != 'CREATE FIRST ADMIN':
        print('Cancelled; no data changed.')
        return False

    name = input('Administrator name: ').strip()
    email = input('Administrator email: ').strip().lower()
    phone = input('Phone number: ').strip()
    address = input('Business/contact address: ').strip()
    area = input('Service area: ').strip()
    password = getpass.getpass('New administrator password (8–72 characters): ')
    password_again = getpass.getpass('Confirm password: ')
    if (not name or len(name) > 100 or not EMAIL_RE.fullmatch(email) or len(email) > 150
            or not phone or len(phone) > 15 or not address or len(address) > 2000
            or not area or len(area) > 60 or not _password_is_valid(password)
            or password != password_again):
        raise ValueError('Invalid administrator details or passwords do not match.')

    database_name = db.engine.url.database or 'milkroute'
    lock_name = 'milkroute:first-admin:' + hashlib.sha256(database_name.encode()).hexdigest()[:16]
    # MySQL/TiDB named locks are session-scoped and survive transaction commits.
    # Keep this dedicated connection open while the application transaction runs.
    with db.engine.connect() as lock_connection:
        lock_acquired = lock_connection.execute(
            text('SELECT GET_LOCK(:lock_name, :timeout)'),
            {'lock_name': lock_name, 'timeout': 10},
        ).scalar_one_or_none()
        if lock_acquired != 1:
            raise RuntimeError('Could not acquire the initial-admin lock; retry after checking the database.')
        try:
            if db.session.scalar(select(User.user_id).where(User.role == 'ADMIN').limit(1)):
                db.session.rollback()
                print('An administrator already exists; no data changed.')
                return False
            if db.session.scalar(select(User.user_id).where(User.email == email).limit(1)):
                raise ValueError('That email is already registered. Choose another address.')

            user = User(
                name=name, email=email, password_hash=hash_password(password), role='ADMIN',
                phone=phone, address=address, area=area,
            )
            db.session.add(user)
            db.session.flush()
            record_audit(user.user_id, 'auth.initial_admin_bootstrap', 'user', user.user_id)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        finally:
            lock_connection.execute(
                text('SELECT RELEASE_LOCK(:lock_name)'), {'lock_name': lock_name}
            )

    print(f'Initial administrator created for {email}. Password was not displayed.')
    return True


if __name__ == '__main__':
    with app.app_context():
        # This also verifies the users table exists, so the schema must be migrated first.
        db.session.execute(select(User.user_id).limit(1)).first()
        db.session.rollback()
        bootstrap_admin()
