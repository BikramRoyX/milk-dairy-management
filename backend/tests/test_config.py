import pytest

from config import validate_production_secrets, validate_test_database_url


def test_production_secret_validation_rejects_missing_and_placeholders():
    errors = validate_production_secrets(None, 'local-only-change-me-too')
    assert any('JWT_SECRET_KEY' in error for error in errors)
    assert any('QR_SECRET' in error for error in errors)


def test_production_secret_validation_rejects_reused_secret():
    secret = 'dairyflow-production-secret-with-enough-length'
    assert validate_production_secrets(secret, secret) == [
        'JWT_SECRET_KEY and QR_SECRET must be different values'
    ]


def test_production_secret_validation_accepts_distinct_strong_secrets():
    assert validate_production_secrets(
        'dairyflow-jwt-production-secret-0123456789',
        'dairyflow-qr-production-secret-9876543210',
    ) == []


def test_production_secret_validation_rejects_example_placeholders():
    errors = validate_production_secrets(
        'replace-with-a-random-secret-at-least-32-characters',
        'replace-with-a-different-random-secret-at-least-32-characters',
    )
    assert len(errors) == 2


def test_application_factory_refuses_weak_non_test_secrets():
    from app import create_app

    class UnsafeProductionConfig:
        APP_ENV = 'production'
        TESTING = False
        SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        JWT_SECRET_KEY = 'short'
        QR_SECRET = 'short'
        FRONTEND_ORIGIN = 'https://dairyflow.example'

    with pytest.raises(RuntimeError, match='Invalid application secrets'):
        create_app(UnsafeProductionConfig)


def test_test_configuration_uses_test_database_not_database_url(monkeypatch):
    from app import create_app

    monkeypatch.setenv('DATABASE_URL', 'mysql+pymysql://not-used.invalid/production')
    monkeypatch.delenv('TEST_DATABASE_URL', raising=False)
    class TestOnlyConfig:
        TESTING = True
        APP_ENV = 'testing'
        TEST_DATABASE_URL = None
        SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://not-used.invalid/production'
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        JWT_SECRET_KEY = 'dairyflow-test-only-jwt-signing-secret'
        QR_SECRET = 'dairyflow-test-only-qr-signing-secret'
        FRONTEND_ORIGIN = 'http://localhost:5173'

    app = create_app(TestOnlyConfig)
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'


def test_test_database_url_rejects_remote_mysql():
    with pytest.raises(RuntimeError, match='local MySQL'):
        validate_test_database_url('mysql+pymysql://user:pass@db.example.invalid/dairy')
