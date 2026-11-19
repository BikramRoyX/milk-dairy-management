import os
# Set isolated test configuration before importing app.py, which exports an app instance.
os.environ['APP_ENV'] = 'testing'
os.environ['JWT_SECRET_KEY'] = 'dairyflow-test-only-jwt-signing-secret'
os.environ['QR_SECRET'] = 'dairyflow-test-only-qr-signing-secret'
import pytest
from app import create_app
from extensions import db
from models import User
from routes.auth import hash_password
class TestConfig:
    TESTING=True
    APP_ENV='testing'
    TEST_DATABASE_URL=os.getenv('TEST_DATABASE_URL', 'sqlite:///:memory:')
    SQLALCHEMY_DATABASE_URI=TEST_DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    JWT_SECRET_KEY=os.environ['JWT_SECRET_KEY']
    QR_SECRET=os.environ['QR_SECRET']
    FRONTEND_ORIGIN='http://localhost:5173'
    JWT_ACCESS_TOKEN_EXPIRES=28800
    LOGIN_MAX_ATTEMPTS=5
    LOGIN_WINDOW_SECONDS=900
    REGISTER_MAX_ATTEMPTS=5
    PASSWORD_RESET_MAX_ATTEMPTS=5
    PASSWORD_RESET_MINUTES=30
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
