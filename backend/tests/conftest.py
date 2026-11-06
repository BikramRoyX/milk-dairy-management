from flask import Flask
from config import Config
from extensions import bcrypt, db, jwt, migrate


def create_test_app():
    class TestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        JWT_SECRET_KEY = "test-jwt-secret"
        SECRET_KEY = "test-secret"
        CORS_ORIGINS = ["http://localhost:5173"]
    app = Flask(__name__)
    app.config.from_object(TestConfig)
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    from routes.auth import auth_bp
    from routes.products import products_bp
    from routes.operations import operations_bp
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(operations_bp, url_prefix="/api")
    return app
