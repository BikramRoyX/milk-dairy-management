import os
from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from extensions import db, jwt


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    CORS(app, origins=[app.config['FRONTEND_ORIGIN']])
    db.init_app(app)
    jwt.init_app(app)
    from routes import register_routes
    register_routes(app)

    @app.get('/api/health')
    def health():
        return jsonify(status='ok')

    @app.errorhandler(ValueError)
    def bad_value(error):
        db.session.rollback()
        return jsonify(error=str(error)), 400

    return app


app = create_app()
if __name__ == '__main__':
    app.run(debug=False)
