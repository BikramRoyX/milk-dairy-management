import pytest

from config import (database_settings, normalize_database_url,
                    validate_production_secrets, validate_test_database_url)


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

    with pytest.raises(RuntimeError, match='Invalid application configuration'):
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


def test_mysql_url_uses_pymysql():
    normalized = normalize_database_url('mysql://user:pass@db.example.test:3306/milkroute', 'development')
    assert normalized.startswith('mysql+pymysql://')


def test_migration_database_settings_normalizes_mysql_and_enables_tls(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('DB_SSL_ENABLED', 'true')
    monkeypatch.delenv('DB_SSL_CA', raising=False)

    url, options = database_settings('mysql://user:pass@db.example.test:4000/milkroute_review')

    assert url.startswith('mysql+pymysql://')
    assert options['pool_pre_ping'] is True
    assert options['pool_size'] == 5
    assert options['connect_args']['connect_timeout'] == 10
    assert isinstance(options['connect_args']['ssl'], __import__('ssl').SSLContext)


def test_migration_database_settings_leaves_sqlite_pool_defaults(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('DB_SSL_ENABLED', 'false')

    url, options = database_settings('sqlite:///migration_test.db')

    assert url == 'sqlite:///migration_test.db'
    assert options == {'pool_pre_ping': True}


def test_staging_refuses_explicitly_disabled_mysql_tls(monkeypatch):
    monkeypatch.setenv('DB_SSL_ENABLED', 'false')
    with pytest.raises(RuntimeError, match='TLS'):
        normalize_database_url('mysql://user:pass@db.example.test:3306/milkroute', 'staging')


def test_staging_runtime_requires_mysql_and_tls():
    from config import validate_runtime_config
    baseline = {
        'APP_ENV': 'staging', 'TESTING': False,
        'SQLALCHEMY_DATABASE_URI': 'mysql+pymysql://user:pass@db.example.test:4000/milkroute',
        'DB_SSL_ENABLED': True,
        'JWT_SECRET_KEY': 'dairyflow-jwt-staging-secret-0123456789',
        'QR_SECRET': 'dairyflow-qr-staging-secret-9876543210',
        'FRONTEND_ORIGIN': 'https://milkroute.example',
        'EMAIL_NOTIFICATIONS_ENABLED': False, 'CELERY_ENABLED': False,
    }
    validate_runtime_config(baseline)
    insecure = {**baseline, 'DB_SSL_ENABLED': False}
    with pytest.raises(RuntimeError, match='TLS'):
        validate_runtime_config(insecure)
    wrong_engine = {**baseline, 'SQLALCHEMY_DATABASE_URI':
                    'postgresql+psycopg://user:pass@db.example.test/milkroute'}
    with pytest.raises(RuntimeError, match='MySQL'):
        validate_runtime_config(wrong_engine)


def test_enabled_email_and_celery_require_service_settings():
    from config import validate_runtime_config
    config = {
        'APP_ENV': 'production', 'TESTING': False,
        'SQLALCHEMY_DATABASE_URI': 'mysql+pymysql://user:pass@db.example.test:3306/milkroute',
        'DB_SSL_ENABLED': True,
        'JWT_SECRET_KEY': 'dairyflow-jwt-production-secret-0123456789',
        'QR_SECRET': 'dairyflow-qr-production-secret-9876543210',
        'FRONTEND_ORIGIN': 'https://milkroute.example',
        'EMAIL_NOTIFICATIONS_ENABLED': True, 'SMTP_HOST': None, 'SMTP_FROM': None,
        'CELERY_ENABLED': True, 'REDIS_URL': None,
    }
    with pytest.raises(RuntimeError, match='SMTP_HOST'):
        validate_runtime_config(config)
    config.update(SMTP_HOST='smtp.example.test', SMTP_FROM='no-reply@example.test')
    with pytest.raises(RuntimeError, match='REDIS_URL'):
        validate_runtime_config(config)


def test_test_database_url_accepts_local_mysql_test_db():
    validate_test_database_url('mysql+pymysql://user:pass@127.0.0.1:3306/milkroute_test')


def test_test_database_url_rejects_remote_mysql():
    with pytest.raises(RuntimeError, match='local MySQL'):
        validate_test_database_url('mysql+pymysql://user:pass@db.example.test:3306/milkroute_test')


def test_test_database_url_rejects_local_mysql_database_without_test_suffix():
    with pytest.raises(RuntimeError, match='end in _test'):
        validate_test_database_url('mysql+pymysql://user:pass@127.0.0.1:3306/milkroute')
