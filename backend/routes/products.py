from flask import Blueprint, jsonify
from models import Product

products_bp = Blueprint("products", __name__)


@products_bp.get("")
def list_products():
    rows = Product.query.filter_by(is_available=True).order_by(Product.name).all()
    return jsonify([{"id": p.id, "name": p.name, "description": p.description,
                     "unit": p.unit, "price": str(p.price), "available": p.is_available}
                    for p in rows])
