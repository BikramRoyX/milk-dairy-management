import os
from sqlalchemy.engine import make_url


MIN_SECRET_LENGTH = 32
INSECURE_SECRET_VALUES = {
    '', 'change-me', 'changeme', 'local-only-change-me',
    'local-only-change-me-too', 'secret',
}


def validate_production_secrets(jwt_secret, qr_secret):
    """Return configuration errors for secrets that are unsafe to deploy."""
    errors = []
    for name, value in (('JWT_SECRET_KEY', jwt_secret), ('QR_SECRET', qr_secret)):
        normalized = value.strip() if isinstance(value, str) else ''
        lowered = normalized.lower()
        if (len(normalized) < MIN_SECRET_LENGTH or lowered in INSECURE_SECRET_VALUES
                or lowered.startswith('replace-with-') or 'placeholder' in lowered):
            errors.append(f'{name} must be a unique, non-placeholder secret of at least {MIN_SECRET_LENGTH} characters')
    normalized_jwt = jwt_secret.strip() if isinstance(jwt_secret, str) else ''
    normalized_qr = qr_secret.strip() if isinstance(qr_secret, str) else ''
    if normalized_jwt and normalized_qr and normalized_jwt == normalized_qr:
        errors.append('JWT_SECRET_KEY and QR_SECRET must be different values')
    return errors


def validate_runtime_config(config):
    """Require explicit test secrets in tests and strong secrets at runtime."""
    if config.get('TESTING') or config.get('APP_ENV') in ('test', 'testing'):
        missing = [name for name in ('JWT_SECRET_KEY', 'QR_SECRET') if not config.get(name)]
        if missing:
            raise RuntimeError('Missing test configuration: ' + ', '.join(missing))
        return
    errors = validate_production_secrets(config.get('JWT_SECRET_KEY'), config.get('QR_SECRET'))
    if config.get('APP_ENV') == 'production':
        database_url = config.get('SQLALCHEMY_DATABASE_URI') or ''
        try:
            database_backend = make_url(database_url).get_backend_name()
        except (TypeError, ValueError):
            database_backend = ''
        if database_backend not in ('mysql', 'mariadb'):
            errors.append('Production DATABASE_URL must use MySQL or MariaDB; SQLite is not supported')
        origin = config.get('FRONTEND_ORIGIN') or ''
        if not origin.startswith('https://') or 'localhost' in origin or '*' in origin:
            errors.append('Production FRONTEND_ORIGIN must be the exact HTTPS frontend origin')
        if config.get('CELERY_ENABLED') and not config.get('REDIS_URL'):
            errors.append('REDIS_URL is required when CELERY_ENABLED=true')
    if errors:
        raise RuntimeError('Invalid application secrets: ' + '; '.join(errors))


def validate_test_database_url(database_url):
    """Restrict test connections to SQLite or a local MySQL instance."""
    try:
        url = make_url(database_url)
    except (TypeError, ValueError) as error:
        raise RuntimeError('Invalid TEST_DATABASE_URL') from error
    backend = url.get_backend_name()
    if backend == 'sqlite':
        return
    if backend in ('mysql', 'mariadb') and url.host in ('localhost', '127.0.0.1', '::1'):
        return
    raise RuntimeError('TEST_DATABASE_URL must use SQLite or a local MySQL database')


class Config:
    APP_ENV = os.getenv('APP_ENV', 'development').lower()
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///dairy.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
    QR_SECRET = os.getenv('QR_SECRET')
    REDIS_URL = os.getenv('REDIS_URL')
    CELERY_ENABLED = os.getenv('CELERY_ENABLED', 'false').lower() == 'true'
    CELERY_BROKER_URL = REDIS_URL
    FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:5173')
    JWT_ACCESS_TOKEN_EXPIRES = 28800
    LOGIN_MAX_ATTEMPTS = int(os.getenv('LOGIN_MAX_ATTEMPTS', '5'))
    LOGIN_WINDOW_SECONDS = int(os.getenv('LOGIN_WINDOW_SECONDS', '900'))
    PASSWORD_RESET_MINUTES = int(os.getenv('PASSWORD_RESET_MINUTES', '30'))
    SMTP_HOST = os.getenv('SMTP_HOST')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USER = os.getenv('SMTP_USER')
    SMTP_PASS = os.getenv('SMTP_PASS')
    SMTP_FROM = os.getenv('SMTP_FROM')
    EMAIL_NOTIFICATIONS_ENABLED = os.getenv('EMAIL_NOTIFICATIONS_ENABLED', 'false').lower() == 'true'
    SENTRY_DSN = os.getenv('SENTRY_DSN')
    SENTRY_ENVIRONMENT = os.getenv('SENTRY_ENVIRONMENT', APP_ENV)
