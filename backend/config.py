import os
import ssl

from sqlalchemy.engine import make_url


MIN_SECRET_LENGTH = 32
INSECURE_SECRET_VALUES = {
    "", "change-me", "changeme", "local-only-change-me",
    "local-only-change-me-too", "secret",
}


def normalize_database_url(value, app_env="development"):
    """Normalize MySQL URLs to PyMySQL and require TLS for hosted deployments."""
    if not value:
        return value
    try:
        url = make_url(value)
    except (TypeError, ValueError) as error:
        raise RuntimeError("DATABASE_URL is invalid") from error

    if url.get_backend_name() == "mysql":
        if url.drivername == "mysql":
            url = url.set(drivername="mysql+pymysql")
        if app_env in {"staging", "production"} and not _truthy(os.getenv("DB_SSL_ENABLED", "true")):
            raise RuntimeError("MySQL connections in staging and production must use TLS")
    return url.render_as_string(hide_password=False)


def database_settings(database_url):
    """Return a normalized SQLAlchemy URL and safe engine options for migrations.

    Alembic can use MIGRATION_DATABASE_URL independently of the web app engine.
    Keep its MySQL TLS and pool settings aligned with create_app().
    """
    app_env = os.getenv("APP_ENV", "development").lower()
    normalized_url = normalize_database_url(database_url, app_env)
    try:
        url = make_url(normalized_url)
    except (TypeError, ValueError) as error:
        raise RuntimeError("Migration database URL is invalid") from error

    options = {"pool_pre_ping": True}
    if url.get_backend_name() == "mysql":
        options.update(
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "2")),
            pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "15")),
            pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "300")),
        )
        ssl_enabled = _truthy(os.getenv(
            "DB_SSL_ENABLED", "true" if app_env in {"staging", "production"} else "false"
        ))
        if ssl_enabled:
            ca_file = os.getenv("DB_SSL_CA")
            options["connect_args"] = {
                "connect_timeout": 10,
                "ssl": ssl.create_default_context(cafile=ca_file or None),
            }
    return normalized_url, options


def _truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def validate_production_secrets(jwt_secret, qr_secret):
    errors = []
    for name, value in (("JWT_SECRET_KEY", jwt_secret), ("QR_SECRET", qr_secret)):
        normalized = value.strip() if isinstance(value, str) else ""
        lowered = normalized.lower()
        if (len(normalized) < MIN_SECRET_LENGTH or lowered in INSECURE_SECRET_VALUES
                or lowered.startswith("replace-with-") or "placeholder" in lowered):
            errors.append(f"{name} must be a unique, non-placeholder secret of at least {MIN_SECRET_LENGTH} characters")
    normalized_jwt = jwt_secret.strip() if isinstance(jwt_secret, str) else ""
    normalized_qr = qr_secret.strip() if isinstance(qr_secret, str) else ""
    if normalized_jwt and normalized_qr and normalized_jwt == normalized_qr:
        errors.append("JWT_SECRET_KEY and QR_SECRET must be different values")
    return errors


def validate_runtime_config(config):
    errors = []
    if config.get("TESTING") or config.get("APP_ENV") in ("test", "testing"):
        missing = [name for name in ("JWT_SECRET_KEY", "QR_SECRET") if not config.get(name)]
        if missing:
            raise RuntimeError("Missing test configuration: " + ", ".join(missing))
        return
    errors.extend(validate_production_secrets(config.get("JWT_SECRET_KEY"), config.get("QR_SECRET")))
    if config.get("APP_ENV") in {"staging", "production"}:
        database_url = config.get("SQLALCHEMY_DATABASE_URI") or ""
        try:
            url = make_url(database_url)
            backend = url.get_backend_name()
        except (TypeError, ValueError):
            url, backend = None, ""
        if backend != "mysql":
            errors.append("Staging and production DATABASE_URL must use MySQL 8 or MySQL-compatible TiDB")
        if backend == "mysql" and not config.get("DB_SSL_ENABLED", True):
            errors.append("Staging and production MySQL connections must require TLS")
        origin = config.get("FRONTEND_ORIGIN") or ""
        if not origin.startswith("https://") or "localhost" in origin or "*" in origin:
            errors.append("Staging and production FRONTEND_ORIGIN must be the exact HTTPS frontend origin")
        if config.get("EMAIL_NOTIFICATIONS_ENABLED") and not all(
                config.get(key) for key in ("SMTP_HOST", "SMTP_FROM")):
            errors.append("Enabled email notifications require SMTP_HOST and SMTP_FROM")
        if config.get("CELERY_ENABLED") and not config.get("REDIS_URL"):
            errors.append("CELERY_ENABLED requires REDIS_URL")
    if errors:
        raise RuntimeError("Invalid application configuration: " + "; ".join(errors))


def validate_test_database_url(database_url):
    """Keep integration tests on disposable local databases, never hosted services."""
    try:
        url = make_url(database_url)
    except (TypeError, ValueError) as error:
        raise RuntimeError("Invalid TEST_DATABASE_URL") from error
    backend = url.get_backend_name()
    if backend == "sqlite":
        return
    if backend == "mysql" and url.host in ("localhost", "127.0.0.1", "::1"):
        if (url.database or "").endswith("_test"):
            return
        raise RuntimeError("Local MySQL TEST_DATABASE_URL database name must end in _test")
    raise RuntimeError("TEST_DATABASE_URL must use SQLite or local MySQL with a _test database name")


class Config:
    APP_ENV = os.getenv("APP_ENV", "development").lower()
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///milkroute.db")
    SQLALCHEMY_DATABASE_URI = normalize_database_url(DATABASE_URL, APP_ENV)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    QR_SECRET = os.getenv("QR_SECRET")
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    JWT_ACCESS_TOKEN_EXPIRES = 28800
    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "900"))
    PASSWORD_RESET_MINUTES = int(os.getenv("PASSWORD_RESET_MINUTES", "30"))
    # Required only when public administrator registration is enabled.
    ADMIN_REGISTRATION_KEY = os.getenv("ADMIN_REGISTRATION_KEY")
    DB_SSL_ENABLED = _truthy(os.getenv(
        "DB_SSL_ENABLED", "true" if APP_ENV in {"staging", "production"} else "false"
    ))
    DB_SSL_CA = os.getenv("DB_SSL_CA")
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "2"))
    DB_POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "15"))
    DB_POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "300"))
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASS = os.getenv("SMTP_PASS")
    SMTP_FROM = os.getenv("SMTP_FROM")
    EMAIL_NOTIFICATIONS_ENABLED = _truthy(os.getenv("EMAIL_NOTIFICATIONS_ENABLED", "false"))
    REDIS_URL = os.getenv("REDIS_URL")
    CELERY_ENABLED = _truthy(os.getenv("CELERY_ENABLED", "false"))
