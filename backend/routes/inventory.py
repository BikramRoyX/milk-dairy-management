from decimal import Decimal,InvalidOperation
from flask import Blueprint,request,jsonify
from extensions import db
from models import Product,Supplier,StockReceipt
from . import role_required
bp=Blueprint('inventory',__name__,url_prefix='/api/inventory')
@bp.get('/low-stock')
@role_required('ADMIN')
def low_stock():
    rows=Product.query.filter(Product.is_active.is_(True),Product.stock_qty<=Product.reorder_level).all()
    return jsonify([dict(product_id=p.product_id,name=p.name,stock_qty=str(p.stock_qty),reorder_level=str(p.reorder_level),unit=p.unit) for p in rows])
@bp.post('/<int:product_id>/restock')
@role_required('ADMIN')
def restock(product_id):
    p=db.get_or_404(Product,product_id)
    try:qty=Decimal(str((request.get_json(silent=True) or {}).get('quantity')))
    except (InvalidOperation,TypeError):return jsonify(error='Invalid quantity'),400
    if qty<=0:return jsonify(error='Quantity must be positive'),400
    p.stock_qty+=qty;db.session.commit();return jsonify(product_id=p.product_id,stock_qty=str(p.stock_qty))
@bp.post('/<int:product_id>/receive')
@role_required('ADMIN')
def receive(product_id):
    p=db.get_or_404(Product,product_id);d=request.get_json(silent=True) or {};supplier=db.session.get(Supplier,d.get('supplier_id'))
    if not supplier or not supplier.is_active:return jsonify(error='Supplier not found'),404
    try:qty,cost=Decimal(str(d.get('quantity'))),Decimal(str(d.get('unit_cost')))
    except (InvalidOperation,TypeError):return jsonify(error='Invalid quantity or cost'),400
    if qty<=0 or cost<0:return jsonify(error='Quantity must be positive and cost not negative'),400
    p.stock_qty+=qty;db.session.add(StockReceipt(product_id=p.product_id,supplier_id=supplier.supplier_id,quantity=qty,unit_cost=cost));db.session.commit();return jsonify(product_id=p.product_id,stock_qty=str(p.stock_qty))
