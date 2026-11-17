from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from functools import wraps


def role_required(*roles):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            verify_jwt_in_request()
            if get_jwt().get('role') not in roles:
                return jsonify(error='Forbidden'), 403
            return fn(*args, **kwargs)
        return wrapped
    return decorate


def register_routes(app):
    from .auth import bp as auth_bp
    from .customers import bp as customers_bp
    from .products import bp as products_bp
    from .orders import bp as orders_bp
    from .subscriptions import bp as subscriptions_bp
    from .deliveries import bp as deliveries_bp
    from .billing import bp as bills_bp
    from .inventory import bp as inventory_bp
    from .complaints import bp as complaints_bp
    from .analytics import bp as analytics_bp
    from .reports import bp as reports_bp
    from .suppliers import bp as suppliers_bp
    from .notifications import bp as notifications_bp
    for blueprint in (auth_bp, customers_bp, products_bp, orders_bp, subscriptions_bp,
                      deliveries_bp, bills_bp, inventory_bp, complaints_bp, analytics_bp,
                      reports_bp, suppliers_bp, notifications_bp):
        app.register_blueprint(blueprint)
