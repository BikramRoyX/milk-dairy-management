from flask import Blueprint,request,jsonify
from extensions import db
from models import Supplier
from . import role_required
bp=Blueprint('suppliers',__name__,url_prefix='/api/suppliers')
def serial(s):return dict(supplier_id=s.supplier_id,name=s.name,phone=s.phone,address=s.address,is_active=s.is_active)
@bp.get('/')
@role_required('ADMIN')
def listing():return jsonify([serial(s) for s in Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()])
@bp.post('/')
@role_required('ADMIN')
def add():
    d=request.get_json(silent=True) or {};name=str(d.get('name','')).strip();phone=str(d.get('phone','')).strip()
    if not name or not phone:return jsonify(error='Name and phone are required'),400
    s=Supplier(name=name,phone=phone,address=d.get('address'));db.session.add(s);db.session.commit();return jsonify(serial(s)),201
@bp.delete('/<int:supplier_id>')
@role_required('ADMIN')
def deactivate(supplier_id):
    s=db.get_or_404(Supplier,supplier_id);s.is_active=False;db.session.commit();return jsonify(message='Supplier deactivated')
