from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from extensions import db
from models import Complaint, Delivery, Product, StockReceipt, Subscription, User

operations_bp = Blueprint("operations", __name__)


def role_required(*roles):
    def decorator(fn):
        from functools import wraps
        @wraps(fn)
        @jwt_required()
        def wrapped(*args, **kwargs):
            if get_jwt().get("role") not in roles:
                return jsonify({"error": "Forbidden"}), 403
            return fn(*args, **kwargs)
        return wrapped
    return decorator


@operations_bp.get("/subscriptions")
@jwt_required()
def subscriptions():
    user_id = int(get_jwt_identity())
    rows = Subscription.query.filter_by(customer_id=user_id).all()
    return jsonify([{"id": s.id, "product": s.product.name, "quantity": str(s.quantity),
                     "frequency": s.frequency, "status": s.status, "start_date": s.start_date.isoformat()}
                    for s in rows])


@operations_bp.post("/subscriptions")
@jwt_required()
def create_subscription():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    try:
        product_id, quantity = int(data["product_id"]), float(data["quantity"])
        from datetime import date
        start_date = date.fromisoformat(data["start_date"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "product_id, positive quantity and ISO start_date are required"}), 400
    frequency = data.get("frequency")
    if quantity <= 0 or frequency not in ("daily", "weekly", "monthly"):
        return jsonify({"error": "Invalid quantity or frequency"}), 400
    product = db.session.get(Product, product_id)
    if not product or not product.is_available:
        return jsonify({"error": "Product unavailable"}), 404
    row = Subscription(customer_id=user_id, product_id=product_id, quantity=quantity,
                       frequency=frequency, start_date=start_date)
    db.session.add(row)
    db.session.commit()
    return jsonify({"id": row.id, "status": row.status}), 201


@operations_bp.post("/complaints")
@jwt_required()
def create_complaint():
    data = request.get_json(silent=True) or {}
    description = str(data.get("description", "")).strip()
    if not description:
        return jsonify({"error": "description is required"}), 400
    row = Complaint(customer_id=int(get_jwt_identity()), description=description)
    db.session.add(row)
    db.session.commit()
    return jsonify({"id": row.id, "status": row.status}), 201


@operations_bp.post("/inventory/receipts")
@role_required("admin")
def receive_stock():
    data = request.get_json(silent=True) or {}
    try:
        product = db.session.get(Product, int(data["product_id"]))
        quantity = float(data["quantity"])
        supplier = str(data["supplier_name"]).strip()
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "product_id, quantity and supplier_name are required"}), 400
    if not product or quantity <= 0 or not supplier:
        return jsonify({"error": "Invalid stock receipt"}), 400
    product.stock_quantity = float(product.stock_quantity) + quantity
    db.session.add(StockReceipt(product_id=product.id, supplier_name=supplier, quantity=quantity))
    db.session.commit()
    return jsonify({"product_id": product.id, "stock_quantity": str(product.stock_quantity)}), 201


@operations_bp.get("/inventory/low-stock")
@role_required("admin")
def low_stock():
    rows = Product.query.filter(Product.stock_quantity <= Product.low_stock_threshold).all()
    return jsonify([{"id": p.id, "name": p.name, "stock_quantity": str(p.stock_quantity),
                     "threshold": str(p.low_stock_threshold)} for p in rows])


@operations_bp.get("/deliveries")
@role_required("admin", "delivery_executive")
def delivery_list():
    claims = get_jwt()
    query = Delivery.query
    if claims.get("role") == "delivery_executive":
        query = query.filter_by(executive_id=int(get_jwt_identity()))
    return jsonify([{"id": d.id, "customer_id": d.customer_id, "executive_id": d.executive_id,
                     "scheduled_for": d.scheduled_for.isoformat(), "status": d.status}
                    for d in query.order_by(Delivery.scheduled_for).all()])
