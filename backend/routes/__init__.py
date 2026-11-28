from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from sqlalchemy import func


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


def page_args(default_per_page=25, max_per_page=100):
    """Parse positive page/per_page query parameters or return None if invalid."""
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(max_per_page, max(1, int(request.args.get('per_page', default_per_page))))
        return page, per_page
    except (TypeError, ValueError):
        return None


def paginate_query(query, count_column, page, per_page):
    """Paginate using direct COUNT(column) + LIMIT/OFFSET for TiDB compatibility."""
    total = query.order_by(None).with_entities(func.count(count_column)).scalar() or 0
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    pages = (total + per_page - 1) // per_page if total else 0
    return items, total, pages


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
    from .audit import bp as audit_bp
    for blueprint in (auth_bp, customers_bp, products_bp, orders_bp, subscriptions_bp,
                      deliveries_bp, bills_bp, inventory_bp, complaints_bp, analytics_bp,
                      reports_bp, suppliers_bp, notifications_bp, audit_bp):
        app.register_blueprint(blueprint)
