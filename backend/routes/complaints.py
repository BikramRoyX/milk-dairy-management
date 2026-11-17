from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import select

from extensions import db
from models import Complaint, User
from services.audit import record_audit
from services.notifications import notify_user
from . import role_required

bp = Blueprint('complaints', __name__, url_prefix='/api/complaints')


def serialize(complaint):
    return {'complaint_id': complaint.complaint_id, 'user_id': complaint.user_id,
            'subject': complaint.subject, 'description': complaint.description,
            'status': complaint.status, 'assigned_to_user_id': complaint.assigned_to_user_id,
            'assigned_to': complaint.assigned_to.name if complaint.assigned_to else None,
            'resolution_notes': complaint.resolution_notes, 'rating': complaint.rating,
            'created_at': complaint.created_at.isoformat(),
            'resolved_at': complaint.resolved_at.isoformat() if complaint.resolved_at else None}


@bp.post('/')
@role_required('CUSTOMER')
def submit():
    data = request.get_json(silent=True) or {}
    subject, description = data.get('subject'), data.get('description')
    if (not isinstance(subject, str) or not subject.strip() or len(subject.strip()) > 150
            or not isinstance(description, str) or not description.strip() or len(description) > 10000):
        return jsonify(error='Subject and description are required and must be within the supported limits'), 400
    user_id = int(get_jwt_identity())
    complaint = Complaint(user_id=user_id, subject=subject.strip(), description=description.strip())
    db.session.add(complaint)
    db.session.flush()
    for admin in User.query.filter_by(role='ADMIN', is_active=True).all():
        notify_user(admin, 'New customer complaint', f'{subject.strip()} (complaint {complaint.complaint_id})')
    record_audit(user_id, 'complaint.create', 'complaint', complaint.complaint_id)
    db.session.commit()
    return jsonify(serialize(complaint)), 201


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    rows = Complaint.query.filter_by(user_id=int(get_jwt_identity())).order_by(
        Complaint.created_at.desc(), Complaint.complaint_id.desc()).limit(250).all()
    return jsonify([serialize(complaint) for complaint in rows])


@bp.get('/')
@role_required('ADMIN')
def listing():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return jsonify(error='Invalid pagination values'), 400
    query = Complaint.query
    status = request.args.get('status')
    if status:
        if status not in ('OPEN', 'IN_PROGRESS', 'RESOLVED'):
            return jsonify(error='Invalid status filter'), 400
        query = query.filter_by(status=status)
    result = query.order_by(Complaint.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize(complaint) for complaint in result.items], page=page,
                   per_page=per_page, total=result.total, pages=result.pages)


@bp.patch('/<int:complaint_id>/assignment')
@role_required('ADMIN')
def assign(complaint_id):
    complaint = db.session.scalar(select(Complaint).where(
        Complaint.complaint_id == complaint_id).with_for_update())
    if not complaint:
        return jsonify(error='Complaint not found'), 404
    data = request.get_json(silent=True) or {}
    assignee_id = data.get('assigned_to_user_id')
    assignee = db.session.get(User, assignee_id) if assignee_id is not None else None
    if assignee_id is not None and (not assignee or assignee.role not in ('ADMIN', 'DELIVERY') or not assignee.is_active):
        return jsonify(error='Active staff account not found'), 404
    complaint.assigned_to_user_id = assignee.user_id if assignee else None
    if assignee:
        notify_user(assignee, 'Complaint assigned', f'Complaint {complaint_id}: {complaint.subject}')
    record_audit(int(get_jwt_identity()), 'complaint.assign', 'complaint', complaint_id,
                 {'assigned_to_user_id': complaint.assigned_to_user_id})
    db.session.commit()
    return jsonify(serialize(complaint))


@bp.patch('/<int:complaint_id>/status')
@role_required('ADMIN')
def status(complaint_id):
    complaint = db.session.scalar(select(Complaint).where(
        Complaint.complaint_id == complaint_id).with_for_update())
    if not complaint:
        return jsonify(error='Complaint not found'), 404
    data = request.get_json(silent=True) or {}
    value = data.get('status')
    if value not in ('OPEN', 'IN_PROGRESS', 'RESOLVED'):
        return jsonify(error='Invalid status'), 400
    notes = data.get('resolution_notes')
    if value == 'RESOLVED' and (not isinstance(notes, str) or not notes.strip()):
        return jsonify(error='Resolution notes are required'), 400
    if notes is not None and (not isinstance(notes, str) or len(notes) > 5000):
        return jsonify(error='Invalid resolution notes'), 400
    complaint.status = value
    complaint.resolution_notes = notes.strip() if notes else complaint.resolution_notes
    complaint.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None) if value == 'RESOLVED' else None
    customer = db.session.get(User, complaint.user_id)
    notify_user(customer, 'Complaint updated', f'Complaint {complaint_id} status: {value}.', email=True)
    record_audit(int(get_jwt_identity()), 'complaint.status_update', 'complaint', complaint_id,
                 {'status': value})
    db.session.commit()
    return jsonify(serialize(complaint))


@bp.post('/<int:complaint_id>/rating')
@role_required('CUSTOMER')
def rate(complaint_id):
    complaint = db.get_or_404(Complaint, complaint_id)
    if complaint.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    if complaint.status != 'RESOLVED' or complaint.rating is not None:
        return jsonify(error='Rating is allowed once, after resolution'), 409
    try:
        rating = int((request.get_json(silent=True) or {}).get('rating'))
    except (TypeError, ValueError):
        return jsonify(error='Rating must be an integer from 1 to 5'), 400
    if not 1 <= rating <= 5:
        return jsonify(error='Rating must be an integer from 1 to 5'), 400
    complaint.rating = rating
    record_audit(complaint.user_id, 'complaint.rate', 'complaint', complaint_id,
                 {'rating': rating})
    db.session.commit()
    return jsonify(serialize(complaint))
