from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Subscription, Product, User
from services.delivery import generate_schedule
from . import role_required
bp=Blueprint('subscriptions',__name__,url_prefix='/api/subscriptions')
PLANS=('DAILY','WEEKLY','MONTHLY')
TRANSITIONS={'pause':('ACTIVE','PAUSED'),'resume':('PAUSED','ACTIVE'),'cancel':('ACTIVE','CANCELLED')}

def serialize(s): return dict(sub_id=s.sub_id,product=s.product.name,quantity=str(s.quantity),plan_type=s.plan_type,status=s.status,start_date=s.start_date.isoformat())
@bp.post('/')
@role_required('CUSTOMER')
def create():
    d=request.get_json(silent=True) or {}; product=db.session.get(Product,d.get('product_id'))
    if not product or not product.is_active:return jsonify(error='Product not available'),404
    try: qty=Decimal(str(d.get('quantity'))); start=date.fromisoformat(d['start_date']) if d.get('start_date') else date.today()+timedelta(days=1)
    except (InvalidOperation,ValueError,TypeError):return jsonify(error='Invalid quantity or date'),400
    plan=d.get('plan_type')
    if qty<=0 or plan not in PLANS or start<date.today():return jsonify(error='Invalid quantity, plan or start date'),400
    if product.stock_qty<qty:return jsonify(error='Insufficient stock'),409
    s=Subscription(user_id=int(get_jwt_identity()),product_id=product.product_id,quantity=qty,plan_type=plan,start_date=start)
    db.session.add(s); db.session.commit()
    if start<=date.today()+timedelta(days=1): generate_schedule(start)
    return jsonify(serialize(s)),201
@bp.get('/mine')
@role_required('CUSTOMER')
def mine(): return jsonify([serialize(s) for s in Subscription.query.filter_by(user_id=int(get_jwt_identity())).all()])
@bp.patch('/<int:sub_id>/<action>')
@role_required('CUSTOMER')
def change(sub_id,action):
    if action not in TRANSITIONS:return jsonify(error='Unknown action'),400
    s=db.get_or_404(Subscription,sub_id)
    if s.user_id!=int(get_jwt_identity()):return jsonify(error='Forbidden'),403
    expected,new=TRANSITIONS[action]
    if s.status!=expected:return jsonify(error=f'Cannot {action} a {s.status} subscription'),409
    s.status=new;db.session.commit();return jsonify(serialize(s))
