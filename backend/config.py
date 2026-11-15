import os


if os.getenv('RAILWAY_ENVIRONMENT') and not os.getenv('DATABASE_URL'):
    raise RuntimeError('DATABASE_URL must be set on Railway; refusing to fall back to SQLite')
for _name in ('JWT_SECRET_KEY', 'QR_SECRET'):
    if os.getenv('RAILWAY_ENVIRONMENT') and not os.getenv(_name):
        raise RuntimeError(_name + ' must be set on Railway')


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///dairy.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'local-only-change-me')
    QR_SECRET = os.getenv('QR_SECRET', 'local-only-change-me-too')
    CELERY_BROKER_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:5173')
    JWT_ACCESS_TOKEN_EXPIRES = 28800
