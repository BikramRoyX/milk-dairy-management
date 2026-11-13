import hmac,io,json
from datetime import date,datetime
from flask import Blueprint,request,jsonify,send_file
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Delivery,Subscription,DeliveryExec
from services.delivery import make_qr_hash
from services.inventory import adjust_stock
from . import role_required
bp=Blueprint('deliveries',__name__,url_prefix='/api/deliveries')
def current_exec():return DeliveryExec.query.filter_by(user_id=int(get_jwt_identity())).first()
@bp.post('/verify')
@role_required('DELIVERY')
def verify():
    data=request.get_json(silent=True) or {}
    try:d=db.session.get(Delivery,int(data.get('delivery_id')))
    except (ValueError,TypeError):d=None
    if not d or d.status!='PENDING' or not d.qr_hash:return jsonify(error='Invalid QR code'),400
    ex=current_exec()
    if not ex or d.exec_id!=ex.exec_id:return jsonify(error='Not your delivery'),403
    expected=make_qr_hash(d.delivery_id,d.sub_id,d.scheduled_date)
    if not(hmac.compare_digest(expected,str(data.get('hash',''))) and hmac.compare_digest(expected,d.qr_hash)):return jsonify(error='Invalid QR code'),400
    try:adjust_stock(d.subscription.product,d.subscription.quantity)
    except ValueError as e:return jsonify(error=str(e)),400
    d.status='DELIVERED';d.confirmed_at=datetime.utcnow();db.session.commit();return jsonify(message='Delivery confirmed')
@bp.get('/today')
@role_required('DELIVERY')
def today():
    ex=current_exec()
    if not ex:return jsonify(error='Executive profile not found'),404
    rows=Delivery.query.filter_by(exec_id=ex.exec_id,scheduled_date=date.today()).all()
    return jsonify([dict(delivery_id=d.delivery_id,status=d.status,customer=d.subscription.user.name,phone=d.subscription.user.phone,address=d.subscription.user.address,product=d.subscription.product.name,quantity=str(d.subscription.quantity)) for d in rows])
@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    rows=Delivery.query.join(Subscription).filter(Subscription.user_id==int(get_jwt_identity())).order_by(Delivery.scheduled_date.desc()).limit(60).all()
    return jsonify([dict(delivery_id=d.delivery_id,date=d.scheduled_date.isoformat(),product=d.subscription.product.name,status=d.status) for d in rows])
@bp.get('/<int:delivery_id>/qr.png')
@role_required('CUSTOMER')
def qr(delivery_id):
    import qrcode
    d=db.get_or_404(Delivery,delivery_id)
    if d.subscription.user_id!=int(get_jwt_identity()):return jsonify(error='Forbidden'),403
    if d.status!='PENDING':return jsonify(error='QR unavailable'),409
    buf=io.BytesIO();qrcode.make(json.dumps({'delivery_id':d.delivery_id,'hash':d.qr_hash})).save(buf,format='PNG');buf.seek(0)
    return send_file(buf,mimetype='image/png')
@bp.post('/<int:delivery_id>/fail')
@role_required('DELIVERY')
def fail(delivery_id):
    d=db.get_or_404(Delivery,delivery_id);ex=current_exec()
    if not ex or d.exec_id!=ex.exec_id or d.status!='PENDING':return jsonify(error='Cannot update this delivery'),403
    d.status='FAILED';db.session.commit();return jsonify(message='Marked as failed')
