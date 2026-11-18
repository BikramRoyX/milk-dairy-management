import os
import json
import logging
if os.getenv('APP_ENV', 'development').lower() != 'production':
    from dotenv import load_dotenv
    load_dotenv()

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text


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
from extensions import db, jwt, migrate


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    if app.config.get('APP_ENV') == 'production':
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
    CORS(app, origins=[app.config['FRONTEND_ORIGIN']])
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db, directory=os.path.join(os.path.dirname(__file__), 'migrations'),
                     compare_type=True, render_as_batch=False)

    if app.config.get('SENTRY_DSN'):
        try:
            import sentry_sdk
            from sentry_sdk.integrations.flask import FlaskIntegration
        except ImportError as error:
            raise RuntimeError('SENTRY_DSN is set but sentry-sdk is not installed') from error
        sentry_sdk.init(
            dsn=app.config['SENTRY_DSN'],
            environment=app.config.get('SENTRY_ENVIRONMENT'),
            integrations=[FlaskIntegration()],
            send_default_pii=False,
            traces_sample_rate=0.0,
        )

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
        checks = {'database': 'ok'}
        try:
            db.session.execute(text('SELECT 1'))
            db.session.rollback()
        except Exception:
            app.logger.exception('Readiness check failed: database')
            db.session.rollback()
            return jsonify(status='unavailable', checks={'database': 'unavailable'}), 503

        if app.config.get('CELERY_ENABLED'):
            try:
                import redis
                redis.from_url(app.config['REDIS_URL'], socket_connect_timeout=1,
                               socket_timeout=1).ping()
                checks['redis'] = 'ok'
            except Exception:
                app.logger.exception('Readiness check failed: Redis')
                checks['redis'] = 'unavailable'
                return jsonify(status='unavailable', checks=checks), 503
            try:
                from tasks import celery
                workers = celery.control.inspect(timeout=1).ping() or {}
                checks['worker'] = 'ok' if workers else 'unavailable'
                if not workers:
                    return jsonify(status='unavailable', checks=checks), 503
            except Exception:
                app.logger.exception('Readiness check failed: worker')
                checks['worker'] = 'unavailable'
                return jsonify(status='unavailable', checks=checks), 503
        else:
            checks.update(redis='not_configured', worker='not_configured')
        return jsonify(status='ok', checks=checks)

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

    return app


app = create_app()
if __name__ == '__main__':
    app.run(debug=False)
