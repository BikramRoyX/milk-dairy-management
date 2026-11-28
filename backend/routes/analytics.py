from collections import Counter
from datetime import timezone
from zoneinfo import ZoneInfo
from flask import Blueprint,jsonify
from sqlalchemy import func
from extensions import db
from models import Bill,Delivery,Subscription,Product,User,Complaint,Order,OrderItem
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
    product_totals={name: float(amount) for name, amount in product}
    area_totals={name: float(amount) for name, amount in area}
    order_products=db.session.query(OrderItem.product_name,func.sum(OrderItem.line_total)).join(Order).filter(Order.status=='FULFILLED').group_by(OrderItem.product_name).all()
    order_areas=db.session.query(User.area,func.sum(OrderItem.line_total)).select_from(OrderItem).join(Order).join(User,User.user_id==Order.user_id).filter(Order.status=='FULFILLED').group_by(User.area).all()
    for name, amount in order_products: product_totals[name]=product_totals.get(name,0)+float(amount)
    for name, amount in order_areas: area_totals[name]=area_totals.get(name,0)+float(amount)
    unassigned = db.session.query(func.count(Delivery.delivery_id)).filter(
        Delivery.status == 'PENDING', Delivery.exec_id.is_(None)).scalar() or 0
    customer_dates = db.session.query(User.created_at).filter_by(role='CUSTOMER').all()
    growth = Counter(
        (created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc))
        .astimezone(BUSINESS_TZ).strftime('%Y-%m')
        for (created_at,) in customer_dates
    )
    rating=db.session.query(func.avg(Complaint.rating)).scalar()
    return jsonify(revenue_billed=str(billed),revenue_collected=str(collected),delivery_success_rate=round(100*done/total,1) if total else 0,unassigned_deliveries=unassigned,sales_by_product=[{'label':n,'value':v} for n,v in sorted(product_totals.items())],sales_by_area=[{'label':n,'value':v} for n,v in sorted(area_totals.items())],customer_growth=[{'label':m,'value':c} for m,c in sorted(growth.items())],avg_complaint_rating=float(rating) if rating is not None else None)
