from datetime import date
from decimal import Decimal,InvalidOperation
from io import BytesIO
from flask import Blueprint,request,jsonify,send_file
from flask_jwt_extended import get_jwt_identity,get_jwt
from sqlalchemy import extract
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Table,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from extensions import db
from models import Bill,User,Delivery,Subscription
from . import role_required
bp=Blueprint('bills',__name__,url_prefix='/api/bills')
def serialize(b):return dict(bill_id=b.bill_id,month=b.billing_month,year=b.billing_year,total_amount=str(b.total_amount),amount_paid=str(b.amount_paid),payment_status=b.payment_status)
def generate_bill(user,month,year):
    if Bill.query.filter_by(user_id=user.user_id,billing_month=month,billing_year=year).first():return None
    rows=Delivery.query.join(Subscription).filter(Subscription.user_id==user.user_id,Delivery.status=='DELIVERED',extract('month',Delivery.scheduled_date)==month,extract('year',Delivery.scheduled_date)==year).all()
    lines=[];total=Decimal('0')
    for delivery in rows:
        product=delivery.subscription.product;qty=delivery.subscription.quantity;amount=qty*product.price_per_unit
        total+=amount;lines.append([str(delivery.scheduled_date),product.name,str(qty),str(product.price_per_unit),str(amount)])
    bill=Bill(user_id=user.user_id,billing_month=month,billing_year=year,total_amount=total);db.session.add(bill);db.session.commit()
    buf=BytesIO();story=[Paragraph(f'Milk Dairy - Bill for {month:02d}/{year}',getSampleStyleSheet()['Title']),Paragraph(f'Customer: {user.name}, {user.address}',getSampleStyleSheet()['Normal']),Spacer(1,12),Table([['Date','Product','Qty','Rate','Amount']]+lines),Paragraph(f'Total payable: Rs {total}',getSampleStyleSheet()['Heading2'])];SimpleDocTemplate(buf,pagesize=A4).build(story);buf.seek(0)
    bill._pdf=buf.getvalue();return bill
@bp.post('/generate')
@role_required('ADMIN')
def generate():
    d=request.get_json(silent=True) or {}
    try:month,year=int(d.get('month',0)),int(d.get('year',0))
    except (ValueError,TypeError):return jsonify(error='Invalid month or year'),400
    if not(1<=month<=12 and year>=2020):return jsonify(error='Invalid month or year'),400
    count=0
    for user in User.query.filter_by(role='CUSTOMER').all():
        if generate_bill(user,month,year):count+=1
    return jsonify(message='Bills generated',count=count)
@bp.get('/mine')
@role_required('CUSTOMER')
def mine():return jsonify([serialize(b) for b in Bill.query.filter_by(user_id=int(get_jwt_identity())).order_by(Bill.billing_year.desc(),Bill.billing_month.desc()).all()])
@bp.get('/')
@role_required('ADMIN')
def listing():return jsonify([serialize(b) for b in Bill.query.order_by(Bill.generated_at.desc()).all()])
@bp.get('/<int:bill_id>/pdf')
@role_required('ADMIN','CUSTOMER')
def pdf(bill_id):
    b=db.get_or_404(Bill,bill_id)
    if get_jwt().get('role')=='CUSTOMER' and b.user_id!=int(get_jwt_identity()):return jsonify(error='Forbidden'),403
    pdf_data=getattr(b,'_pdf',None)
    if pdf_data is None:
        user=db.session.get(User,b.user_id);buf=BytesIO();SimpleDocTemplate(buf,pagesize=A4).build([Paragraph(f'Milk Dairy - Bill for {b.billing_month:02d}/{b.billing_year}',getSampleStyleSheet()['Title']),Paragraph(f'Customer: {user.name}',getSampleStyleSheet()['Normal']),Paragraph(f'Total payable: Rs {b.total_amount}',getSampleStyleSheet()['Heading2'])]);pdf_data=buf.getvalue()
    return send_file(BytesIO(pdf_data),mimetype='application/pdf',download_name=f'bill_{b.bill_id}.pdf')
@bp.post('/<int:bill_id>/payment')
@role_required('ADMIN')
def payment(bill_id):
    b=db.get_or_404(Bill,bill_id)
    try:amount=Decimal(str((request.get_json(silent=True) or {}).get('amount')))
    except (InvalidOperation,TypeError):return jsonify(error='Invalid amount'),400
    if amount<=0:return jsonify(error='Amount must be positive'),400
    b.amount_paid=min(b.total_amount,b.amount_paid+amount);b.payment_status='PAID' if b.amount_paid>=b.total_amount else 'PARTIAL';db.session.commit();return jsonify(serialize(b))
