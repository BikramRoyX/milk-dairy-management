from collections import Counter
from datetime import timezone
from zoneinfo import ZoneInfo
from flask import Blueprint,jsonify
from sqlalchemy import func
from extensions import db
from models import Bill,Delivery,Subscription,Product,User,Complaint
from . import role_required
bp=Blueprint('analytics',__name__,url_prefix='/api/analytics')
BUSINESS_TZ=ZoneInfo('Asia/Kolkata')
@bp.get('/summary')
@role_required('ADMIN')
def summary():
    billed,collected=db.session.query(func.coalesce(func.sum(Bill.total_amount),0),func.coalesce(func.sum(Bill.amount_paid),0)).one()
    counts=dict(db.session.query(Delivery.status,func.count()).group_by(Delivery.status).all());done=counts.get('DELIVERED',0);total=done+counts.get('FAILED',0)+counts.get('EXPIRED',0)
    value=Subscription.quantity*func.coalesce(Subscription.unit_price,Product.price_per_unit)
    product=db.session.query(Product.name,func.sum(value)).select_from(Delivery).join(Subscription).join(Product).filter(Delivery.status=='DELIVERED').group_by(Product.name).all()
    area=db.session.query(User.area,func.sum(value)).select_from(Delivery).join(Subscription).join(Product).join(User,User.user_id==Subscription.user_id).filter(Delivery.status=='DELIVERED').group_by(User.area).all()
    growth=Counter((user.created_at if user.created_at.tzinfo else user.created_at.replace(tzinfo=timezone.utc)).astimezone(BUSINESS_TZ).strftime('%Y-%m') for user in User.query.filter_by(role='CUSTOMER').all())
    rating=db.session.query(func.avg(Complaint.rating)).scalar()
    return jsonify(revenue_billed=str(billed),revenue_collected=str(collected),delivery_success_rate=round(100*done/total,1) if total else 0,sales_by_product=[{'label':n,'value':float(v)} for n,v in product],sales_by_area=[{'label':n,'value':float(v)} for n,v in area],customer_growth=[{'label':m,'value':c} for m,c in sorted(growth.items())],avg_complaint_rating=float(rating) if rating is not None else None)
