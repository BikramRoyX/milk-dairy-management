from datetime import date, datetime
from decimal import Decimal
import hmac
import io
import json
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Delivery, Subscription, DeliveryExec, Product
from services.delivery import make_qr_hash
from services.inventory import adjust_stock
from . import role_required

bp = Blueprint('deliveries', __name__, url_prefix='/api/deliveries')


def current_exec():
    return DeliveryExec.query.filter_by(user_id=int(get_jwt_identity()), is_active=True).first()


@bp.post('/verify')
@role_required('DELIVERY')
def verify():
    data = request.get_json(silent=True) or {}
    try:
        delivery_id = int(data.get('delivery_id'))
    except (ValueError, TypeError):
        return jsonify(error='Invalid QR code'), 400
    delivery = db.session.execute(db.select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update()).scalar_one_or_none()
    if not delivery or delivery.status != 'PENDING' or not delivery.qr_hash:
        return jsonify(error='Invalid QR code'), 400
    if delivery.scheduled_date != date.today():
        return jsonify(error='QR code is only valid on the scheduled delivery date'), 400
    executive = current_exec()
    if not executive or delivery.exec_id != executive.exec_id:
        return jsonify(error='Not your delivery'), 403
    expected = make_qr_hash(delivery.delivery_id, delivery.sub_id, delivery.scheduled_date)
    supplied = str(data.get('hash', ''))
    if not (hmac.compare_digest(expected, supplied) and hmac.compare_digest(expected, delivery.qr_hash)):
        return jsonify(error='Invalid QR code'), 400
    try:
        product = db.session.execute(db.select(Product).where(
            Product.product_id == delivery.subscription.product_id).with_for_update()).scalar_one()
        adjust_stock(product, Decimal(delivery.subscription.quantity), reason='DELIVERY',
                     reference_id=delivery.delivery_id, actor_id=int(get_jwt_identity()))
        delivery.status = 'DELIVERED'
        delivery.confirmed_at = datetime.utcnow()
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        return jsonify(error=str(error)), 400
    except Exception:
        db.session.rollback()
        raise
    return jsonify(message='Delivery confirmed')


@bp.get('/today')
@role_required('DELIVERY')
def today():
    executive = current_exec()
    if not executive:
        return jsonify(error='Executive profile not found'), 404
    rows = Delivery.query.filter_by(exec_id=executive.exec_id, scheduled_date=date.today()).all()
    return jsonify([dict(delivery_id=d.delivery_id, status=d.status,
                         customer=d.subscription.user.name, phone=d.subscription.user.phone,
                         address=d.subscription.user.address, product=d.subscription.product.name,
                         quantity=str(d.subscription.quantity), unit=d.subscription.product.unit)
                    for d in rows])


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    rows = (Delivery.query.join(Subscription)
            .filter(Subscription.user_id == int(get_jwt_identity()))
            .order_by(Delivery.scheduled_date.desc()).limit(60).all())
    return jsonify([dict(delivery_id=d.delivery_id, date=d.scheduled_date.isoformat(),
                         product=d.subscription.product.name, quantity=str(d.subscription.quantity),
                         status=d.status) for d in rows])


@bp.get('/<int:delivery_id>/qr.png')
@role_required('CUSTOMER')
def qr(delivery_id):
    import qrcode
    delivery = db.get_or_404(Delivery, delivery_id)
    if delivery.subscription.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    if delivery.status != 'PENDING' or delivery.scheduled_date != date.today():
        return jsonify(error='QR is only available for a pending delivery scheduled today'), 409
    buf = io.BytesIO()
    qrcode.make(json.dumps({'delivery_id': delivery.delivery_id, 'hash': delivery.qr_hash})).save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')


@bp.post('/<int:delivery_id>/fail')
@role_required('DELIVERY')
def fail(delivery_id):
    delivery = db.session.execute(db.select(Delivery).where(
        Delivery.delivery_id == delivery_id).with_for_update()).scalar_one_or_none()
    executive = current_exec()
    if not delivery or not executive or delivery.exec_id != executive.exec_id or delivery.status != 'PENDING':
        return jsonify(error='Cannot update this delivery'), 403
    delivery.status = 'FAILED'
    db.session.commit()
    return jsonify(message='Marked as failed')
