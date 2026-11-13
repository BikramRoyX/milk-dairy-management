from flask import Blueprint,request,jsonify
from datetime import datetime
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Complaint
from . import role_required
bp=Blueprint('complaints',__name__,url_prefix='/api/complaints')
def serialize(c):return dict(complaint_id=c.complaint_id,subject=c.subject,description=c.description,status=c.status,rating=c.rating,created_at=str(c.created_at))
@bp.post('/')
@role_required('CUSTOMER')
def submit():
    d=request.get_json(silent=True) or {};subject=str(d.get('subject','')).strip();description=str(d.get('description','')).strip()
    if not subject or not description:return jsonify(error='Subject and description are required'),400
    c=Complaint(user_id=int(get_jwt_identity()),subject=subject[:150],description=description);db.session.add(c);db.session.commit();return jsonify(serialize(c)),201
@bp.get('/mine')
@role_required('CUSTOMER')
def mine():return jsonify([serialize(c) for c in Complaint.query.filter_by(user_id=int(get_jwt_identity())).order_by(Complaint.created_at.desc()).all()])
@bp.get('/')
@role_required('ADMIN')
def listing():return jsonify([serialize(c) for c in Complaint.query.order_by(Complaint.created_at.desc()).all()])
@bp.patch('/<int:complaint_id>/status')
@role_required('ADMIN')
def status(complaint_id):
    c=db.get_or_404(Complaint,complaint_id);value=(request.get_json(silent=True) or {}).get('status')
    if value not in ('OPEN','IN_PROGRESS','RESOLVED'):return jsonify(error='Invalid status'),400
    c.status=value;c.resolved_at=datetime.utcnow() if value=='RESOLVED' else None;db.session.commit();return jsonify(serialize(c))
@bp.post('/<int:complaint_id>/rating')
@role_required('CUSTOMER')
def rate(complaint_id):
    c=db.get_or_404(Complaint,complaint_id)
    if c.user_id!=int(get_jwt_identity()):return jsonify(error='Forbidden'),403
    if c.status!='RESOLVED' or c.rating is not None:return jsonify(error='Rating allowed once, after resolution'),409
    try:value=int((request.get_json(silent=True) or {}).get('rating'))
    except (TypeError,ValueError):return jsonify(error='Rating must be 1 to 5'),400
    if not 1<=value<=5:return jsonify(error='Rating must be 1 to 5'),400
    c.rating=value;db.session.commit();return jsonify(serialize(c))
