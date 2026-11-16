import os

# These values are deliberately test-only and set before app.py is imported. The
# production Config class has no fallback secrets.
os.environ.setdefault('SECRET_KEY', 'pytest-only-secret-not-for-production')
os.environ.setdefault('JWT_SECRET_KEY', 'pytest-only-jwt-secret-not-for-production')
os.environ.setdefault('QR_SECRET', 'pytest-only-qr-secret-not-for-production')
os.environ.setdefault('TEST_DATABASE_URL', 'sqlite:///:memory:')

import pytest
from app import create_app
from extensions import db
from models import User
from routes.auth import hash_password


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ['TEST_DATABASE_URL']
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ['SECRET_KEY']
    JWT_SECRET_KEY = os.environ['JWT_SECRET_KEY']
    QR_SECRET = os.environ['QR_SECRET']
    FRONTEND_ORIGIN = 'http://localhost:5173'
    JWT_ACCESS_TOKEN_EXPIRES = 28800
    LOGIN_ATTEMPT_LIMIT = 5
    LOGIN_ATTEMPT_WINDOW_MINUTES = 15
    PASSWORD_RESET_TTL_SECONDS = 1800


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        db.session.add_all([
            User(name='Admin', email='admin@test.com', password_hash=hash_password('Admin@1234'),
                 role='ADMIN', phone='999', address='Office', area='North'),
            User(name='Asha', email='asha@test.com', password_hash=hash_password('Asha@1234'),
                 role='CUSTOMER', phone='888', address='Customer Road', area='North'),
        ])
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email='admin@test.com', password='Admin@1234'):
    response = client.post('/api/auth/login', json={'email': email, 'password': password})
    assert response.status_code == 200, response.get_json()
    return {'Authorization': 'Bearer ' + response.get_json()['access_token']}
