import pytest

from config import (database_settings, normalize_database_url, validate_production_secrets,
                    validate_runtime_config, validate_test_database_url)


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
    with pytest.raises(RuntimeError, match='local disposable'):
        validate_test_database_url('mysql+pymysql://user:pass@db.example.invalid/dairy')


def test_postgres_urls_are_normalized_for_psycopg3():
    assert normalize_database_url('postgres://user:secret@db.example.invalid/app') == (
        'postgresql+psycopg://user:secret@db.example.invalid/app'
    )
    assert normalize_database_url('postgresql://user:secret@db.example.invalid/app') == (
        'postgresql+psycopg://user:secret@db.example.invalid/app'
    )


def test_test_database_url_accepts_only_local_named_postgres_test_database():
    validate_test_database_url('postgresql+psycopg://user:pass@127.0.0.1:5432/milkroute_test')
    with pytest.raises(RuntimeError, match='local disposable'):
        validate_test_database_url('postgresql+psycopg://user:pass@db.example.invalid/milkroute_test')
    with pytest.raises(RuntimeError, match='end in _test'):
        validate_test_database_url('postgresql+psycopg://user:pass@127.0.0.1:5432/production')


def test_remote_production_postgres_requires_tls():
    config = {
        'TESTING': False, 'APP_ENV': 'production',
        'SQLALCHEMY_DATABASE_URI': 'postgresql+psycopg://user:pass@db.example.invalid/milkroute?sslmode=disable',
        'JWT_SECRET_KEY': 'dairyflow-jwt-production-secret-0123456789',
        'QR_SECRET': 'dairyflow-qr-production-secret-9876543210',
        'FRONTEND_ORIGIN': 'https://milkroute.example',
    }
    with pytest.raises(RuntimeError, match='require TLS'):
        validate_runtime_config(config)


def test_staging_configuration_enforces_production_database_and_tls_rules():
    config = {
        'TESTING': False, 'APP_ENV': 'staging',
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'JWT_SECRET_KEY': 'dairyflow-jwt-staging-secret-0123456789',
        'QR_SECRET': 'dairyflow-qr-staging-secret-9876543210',
        'FRONTEND_ORIGIN': 'https://review.example',
    }
    with pytest.raises(RuntimeError, match='Production DATABASE_URL must use PostgreSQL'):
        validate_runtime_config(config)


def test_staging_configuration_accepts_tls_postgres_and_exact_https_origin():
    config = {
        'TESTING': False, 'APP_ENV': 'staging',
        'SQLALCHEMY_DATABASE_URI': 'postgresql+psycopg://user:pass@db.example.invalid/milkroute?sslmode=require',
        'JWT_SECRET_KEY': 'dairyflow-jwt-staging-secret-0123456789',
        'QR_SECRET': 'dairyflow-qr-staging-secret-9876543210',
        'FRONTEND_ORIGIN': 'https://review.example',
    }
    validate_runtime_config(config)


def test_config_adds_tls_and_bounded_pool_to_remote_postgres(monkeypatch):
    monkeypatch.delenv('DB_POOL_SIZE', raising=False)
    monkeypatch.delenv('DB_MAX_OVERFLOW', raising=False)
    uri, options = database_settings('postgresql://user:secret@db.example.invalid/milkroute')
    assert uri.startswith('postgresql+psycopg://')
    assert 'sslmode=require' in uri
    assert 'connect_timeout=10' in uri
    assert options['pool_size'] == 3
    assert options['max_overflow'] == 1
    assert options['connect_args']['prepare_threshold'] is None
