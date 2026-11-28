from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import func

from extensions import db
from models import Notification
from . import page_args, paginate_query, role_required

bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


def serialize(row):
    return {'notification_id': row.notif_id, 'channel': row.channel,
            'subject': row.subject, 'message': row.message, 'is_read': row.is_read,
            'sent_at': row.sent_at.isoformat()}


@bp.get('/unread-count')
@role_required('ADMIN', 'CUSTOMER', 'DELIVERY')
def unread_count():
    count = (db.session.query(func.count(Notification.notif_id))
             .filter_by(user_id=int(get_jwt_identity()), is_read=False)
             .scalar() or 0)
    return jsonify(unread_count=count)


@bp.get('/mine')
@role_required('ADMIN', 'CUSTOMER', 'DELIVERY')
def mine():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = Notification.query.filter_by(user_id=int(get_jwt_identity()))
    if request.args.get('unread') == 'true':
        query = query.filter_by(is_read=False)
    items, total, pages = paginate_query(
        query.order_by(Notification.sent_at.desc(), Notification.notif_id.desc()),
        Notification.notif_id, page, per_page,
    )
    return jsonify(items=[serialize(row) for row in items], page=page,
                   per_page=per_page, total=total, pages=pages)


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
