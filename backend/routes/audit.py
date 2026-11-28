from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from extensions import db
from models import AuditLog, User
from . import page_args, paginate_query, role_required

bp = Blueprint('audit', __name__, url_prefix='/api/audit-logs')


@bp.get('/')
@role_required('ADMIN')
def listing():
    pagination = page_args()
    if pagination is None:
        return jsonify(error='Invalid pagination values'), 400
    page, per_page = pagination
    query = db.session.query(AuditLog, User.name, User.email).outerjoin(
        User, User.user_id == AuditLog.actor_user_id
    )
    action = request.args.get('action', '').strip()[:80]
    entity_type = request.args.get('entity_type', '').strip()[:60]
    search = request.args.get('q', '').strip()[:100]
    if action:
        query = query.filter(AuditLog.action == action)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if search:
        like = f'%{search}%'
        query = query.filter(or_(
            AuditLog.action.ilike(like),
            AuditLog.entity_type.ilike(like),
            AuditLog.entity_id.ilike(like),
            User.name.ilike(like),
            User.email.ilike(like),
        ))
    items, total, pages = paginate_query(
        query.order_by(AuditLog.created_at.desc(), AuditLog.audit_id.desc()),
        AuditLog.audit_id, page, per_page,
    )
    return jsonify(
        items=[{
            'audit_id': log.audit_id,
            'actor_user_id': log.actor_user_id,
            'actor_name': actor_name,
            'actor_email': actor_email,
            'action': log.action,
            'entity_type': log.entity_type,
            'entity_id': log.entity_id,
            'details': log.details,
            'created_at': log.created_at.isoformat(),
        } for log, actor_name, actor_email in items],
        page=page, per_page=per_page, total=total, pages=pages,
    )
