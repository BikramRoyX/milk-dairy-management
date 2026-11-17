from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from extensions import db
from models import Notification
from . import role_required

bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


def serialize(row):
    return {'notification_id': row.notif_id, 'channel': row.channel,
            'subject': row.subject, 'message': row.message, 'is_read': row.is_read,
            'sent_at': row.sent_at.isoformat()}


@bp.get('/mine')
@role_required('ADMIN', 'CUSTOMER', 'DELIVERY')
def mine():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return jsonify(error='Invalid pagination values'), 400
    query = Notification.query.filter_by(user_id=int(get_jwt_identity()))
    if request.args.get('unread') == 'true':
        query = query.filter_by(is_read=False)
    result = query.order_by(Notification.sent_at.desc(), Notification.notif_id.desc()).paginate(
        page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize(row) for row in result.items], page=page,
                   per_page=per_page, total=result.total, pages=result.pages)


@bp.patch('/<int:notification_id>/read')
@role_required('ADMIN', 'CUSTOMER', 'DELIVERY')
def mark_read(notification_id):
    row = Notification.query.filter_by(notif_id=notification_id,
                                       user_id=int(get_jwt_identity())).first()
    if not row:
        return jsonify(error='Notification not found'), 404
    row.is_read = True
    db.session.commit()
    return jsonify(serialize(row))


@bp.post('/read-all')
@role_required('ADMIN', 'CUSTOMER', 'DELIVERY')
def mark_all_read():
    count = Notification.query.filter_by(user_id=int(get_jwt_identity()), is_read=False).update(
        {'is_read': True}, synchronize_session=False)
    db.session.commit()
    return jsonify(updated=count)
