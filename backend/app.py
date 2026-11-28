import os
import json
import logging
import ssl
if os.getenv('APP_ENV', 'development').lower() != 'production':
    from dotenv import load_dotenv
    load_dotenv()

from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import inspect, text


class JsonLogFormatter(logging.Formatter):
    def format(self, record):
        item = {
            'timestamp': self.formatTime(record, datefmt='%Y-%m-%dT%H:%M:%S%z'),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info:
            item['exception'] = self.formatException(record.exc_info)
        return json.dumps(item, ensure_ascii=False)
from config import Config, validate_runtime_config, validate_test_database_url
from extensions import db, jwt


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    if app.config.get('APP_ENV') in ('staging', 'production'):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        app.logger.handlers.clear()
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
    if app.config.get('TESTING') or app.config.get('APP_ENV') in ('test', 'testing'):
        # Test runs must never inherit DATABASE_URL, which may point at a real service.
        app.config['SQLALCHEMY_DATABASE_URI'] = app.config.get('TEST_DATABASE_URL') or os.getenv(
            'TEST_DATABASE_URL', 'sqlite:///:memory:')
        validate_test_database_url(app.config['SQLALCHEMY_DATABASE_URI'])
    validate_runtime_config(app.config)
    cors_origins = [
        origin.strip().rstrip('/')
        for origin in str(app.config['FRONTEND_ORIGIN']).split(',')
        if origin.strip()
    ]
    CORS(
        app,
        origins=cors_origins,
        methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
        allow_headers=['Authorization', 'Content-Type'],
        supports_credentials=False,
    )
    from sqlalchemy.engine import make_url
    database_url = make_url(app.config['SQLALCHEMY_DATABASE_URI'])
    if database_url.get_backend_name() == 'mysql':
        engine_options = {
            **app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {}),
            'pool_size': int(app.config.get('DB_POOL_SIZE', 5)),
            'max_overflow': int(app.config.get('DB_MAX_OVERFLOW', 2)),
            'pool_timeout': int(app.config.get('DB_POOL_TIMEOUT', 15)),
            'pool_recycle': int(app.config.get('DB_POOL_RECYCLE', 300)),
        }
        ssl_enabled = app.config.get('DB_SSL_ENABLED', app.config.get('APP_ENV') in ('staging', 'production'))
        if ssl_enabled:
            ca_file = app.config.get('DB_SSL_CA')
            engine_options['connect_args'] = {
                'connect_timeout': 10,
                'ssl': ssl.create_default_context(cafile=ca_file or None),
            }
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = engine_options
    db.init_app(app)
    from extensions import migrate
    migrate.init_app(app, db, compare_type=True)
    jwt.init_app(app)

    @jwt.token_in_blocklist_loader
    def token_is_revoked(_jwt_header, jwt_payload):
        from models import RevokedToken, User
        user = db.session.get(User, int(jwt_payload['sub']))
        if not user or not user.is_active or jwt_payload.get('auth_version') != user.auth_version:
            return True
        return db.session.get(RevokedToken, jwt_payload['jti']) is not None

    from routes import register_routes
    register_routes(app)

    @app.get('/api/health/live')
    @app.get('/api/health')
    def health_live():
        return jsonify(status='ok')

    @app.get('/api/health/ready')
    def health_ready():
        checks = {}
        try:
            db.session.execute(text('SELECT 1'))
            db.session.rollback()
            checks['database'] = 'ok'
            schema_inspector = inspect(db.engine)
            present_tables = set(schema_inspector.get_table_names())
            expected_tables = set(db.metadata.tables)
            missing_tables = expected_tables - present_tables
            missing_columns = []
            for table_name in sorted(expected_tables & present_tables):
                present_columns = {column['name'] for column in schema_inspector.get_columns(table_name)}
                expected_columns = {column.name for column in db.metadata.tables[table_name].columns}
                missing_columns.extend((table_name, name) for name in expected_columns - present_columns)
            if missing_tables or missing_columns:
                app.logger.error(
                    'Readiness check failed: database schema is incomplete (%s tables and %s columns missing)',
                    len(missing_tables), len(missing_columns))
                return jsonify(status='unavailable', checks={
                    **checks, 'schema': 'unavailable',
                }), 503
            checks['schema'] = 'ok'
        except Exception:
            app.logger.exception('Readiness check failed: database')
            db.session.rollback()
            return jsonify(status='unavailable', checks={'database': 'unavailable'}), 503

        if app.config.get('CELERY_ENABLED'):
            try:
                from redis import Redis
                Redis.from_url(app.config['REDIS_URL'], socket_connect_timeout=3,
                               socket_timeout=3).ping()
                checks['redis'] = 'ok'
            except Exception:
                app.logger.exception('Readiness check failed: Redis broker')
                return jsonify(status='unavailable', checks={**checks, 'redis': 'unavailable'}), 503

        return jsonify(status='ok', checks=checks)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        if app.config.get('APP_ENV') in ('staging', 'production'):
            response.headers.setdefault('Strict-Transport-Security',
                                        'max-age=31536000; includeSubDomains')
        response.headers.setdefault(
            'Content-Security-Policy',
            "default-src 'none'; base-uri 'none'; form-action 'none'; "
            "frame-ancestors 'none'; object-src 'none'")
        response.headers.setdefault(
            'Permissions-Policy', 'geolocation=(), microphone=(), camera=()')
        if request.path.startswith('/api/auth/'):
            response.headers.setdefault('Cache-Control', 'no-store')
        return response

    @app.errorhandler(ValueError)
    def bad_value(_error):
        db.session.rollback()
        return jsonify(error='Invalid request'), 400

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error='Resource not found'), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception('Unhandled application error', exc_info=error)
        db.session.rollback()
        return jsonify(error='Internal server error'), 500

    @app.cli.command('create-admin')
    def create_admin_command():
        """Create the first administrator for an initialized database."""
        import click
        from sqlalchemy.exc import IntegrityError
        from models import User
        from routes.auth import EMAIL_RE, _password_is_valid, hash_password

        if User.query.filter_by(role='ADMIN').first():
            raise click.ClickException(
                'An administrator already exists. Sign in and manage staff from the Admin workspace.'
            )

        name = click.prompt('Administrator full name').strip()
        email = click.prompt('Administrator email').strip().lower()
        phone = click.prompt('Phone number').strip()
        address = click.prompt('Business address').strip()
        area = click.prompt('Delivery area').strip()
        password = click.prompt('Password (minimum 8 characters)', hide_input=True,
                                confirmation_prompt=True)
        if (not name or len(name) > 100 or not EMAIL_RE.fullmatch(email) or len(email) > 150
                or not phone or len(phone) > 15 or not address or not area or len(area) > 60
                or not _password_is_valid(password)):
            raise click.ClickException('Invalid administrator details; no account was created.')
        if User.query.filter_by(email=email).first():
            raise click.ClickException('That email is already registered.')

        try:
            user = User(name=name, email=email, password_hash=hash_password(password),
                        role='ADMIN', phone=phone, address=address, area=area)
            db.session.add(user)
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException('Could not create administrator; check for an existing account.') from error
        except Exception as error:
            db.session.rollback()
            app.logger.exception('Administrator bootstrap failed')
            raise click.ClickException('Could not create administrator; check database connectivity.') from error
        click.echo(f'Administrator account created for {email}. You can now sign in using the Admin portal.')

    @app.cli.command('cleanup-tokens')
    def cleanup_tokens_command():
        """Delete expired revoked JWTs and consumed/expired password-reset tokens."""
        import click
        from datetime import datetime, timezone
        from models import PasswordResetToken, RevokedToken

        now = datetime.now(timezone.utc)
        revoked_deleted = RevokedToken.query.filter(RevokedToken.expires_at < now).delete(synchronize_session=False)
        reset_deleted = PasswordResetToken.query.filter(
            (PasswordResetToken.expires_at < now) | PasswordResetToken.used_at.isnot(None)
        ).delete(synchronize_session=False)
        db.session.commit()
        click.echo(f'Cleaned up {revoked_deleted} expired revoked tokens and {reset_deleted} reset tokens.')

    return app


app = create_app()
if __name__ == '__main__':
    app.run(debug=False)
