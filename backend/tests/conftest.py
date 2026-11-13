import os
os.environ.setdefault('DATABASE_URL','sqlite:///:memory:')
os.environ.setdefault('JWT_SECRET_KEY','test-jwt-secret-not-for-production')
os.environ.setdefault('QR_SECRET','test-qr-secret')
import pytest
from app import create_app
from extensions import db
from models import User
from routes.auth import hash_password
class TestConfig:
    TESTING=True
    SQLALCHEMY_DATABASE_URI='sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    JWT_SECRET_KEY='test-jwt-secret'
    QR_SECRET='test-qr-secret'
    FRONTEND_ORIGIN='http://localhost:5173'
    JWT_ACCESS_TOKEN_EXPIRES=28800
@pytest.fixture
def app():
    application=create_app(TestConfig)
    with application.app_context():
        db.create_all()
        db.session.add_all([User(name='Admin',email='admin@test.com',password_hash=hash_password('Admin@1234'),role='ADMIN',phone='999',address='Office',area='North'),User(name='Asha',email='asha@test.com',password_hash=hash_password('Asha@1234'),role='CUSTOMER',phone='999',address='Home',area='North')]);db.session.commit()
        yield application
        db.session.remove();db.drop_all()
@pytest.fixture
def client(app):return app.test_client()
def login(client,email='admin@test.com',password='Admin@1234'):
    response=client.post('/api/auth/login',json={'email':email,'password':password});return {'Authorization':'Bearer '+response.get_json()['access_token']}
