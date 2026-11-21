import csv
from flask import Blueprint,request,jsonify,send_file
from datetime import date,datetime,time,timezone,timedelta
from zoneinfo import ZoneInfo
from io import BytesIO, StringIO
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4,landscape
from reportlab.platypus import SimpleDocTemplate,Table,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from models import Bill, Delivery,DeliveryExec,Product,Complaint,User,Order,Subscription,StockMovement
from extensions import db
from . import role_required
from services.delivery import business_today
bp=Blueprint('reports',__name__,url_prefix='/api/reports')
BUSINESS_TZ=ZoneInfo('Asia/Kolkata')

def utc_day_bounds(day):
    start=datetime.combine(day,time.min,tzinfo=BUSINESS_TZ).astimezone(timezone.utc)
    end=datetime.combine(day+timedelta(days=1),time.min,tzinfo=BUSINESS_TZ).astimezone(timezone.utc)
    return start,end
def safe_cell(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):
        return "'"+value
    return value
@bp.get('/delivery-schedule')
@role_required('ADMIN')
def delivery_schedule():
    try:day=date.fromisoformat(request.args.get('date',business_today().isoformat()))
    except ValueError:return jsonify(error='Invalid date'),400
    rows=[]
    for d in Delivery.query.filter_by(scheduled_date=day).order_by(Delivery.exec_id).all():
        ex=db.session.get(DeliveryExec,d.exec_id) if d.exec_id else None
        if d.subscription:
            customer=d.subscription.user;product=d.subscription.product;quantity=d.subscription.quantity
            address=customer.address;phone=customer.phone;source='Subscription'
        else:
            item=d.order_item;order=item.order;customer=order.user;product=item.product;quantity=item.quantity
            address=order.address.address if order.address else customer.address
            phone=order.address.phone if order.address else customer.phone
            source=f'Order {order.order_id}'
        rows.append([ex.user.name if ex else 'Unassigned',source,customer.name,phone,address,product.name,str(quantity),d.status])
    if request.args.get('format') == 'csv':
        return export_report('Daily Delivery Schedule',['Executive','Source','Customer','Phone','Address','Product','Qty','Status'],rows)
    if request.args.get('format') not in (None,'pdf'):
        return jsonify(error='format must be pdf or csv'),400
    buf=BytesIO();SimpleDocTemplate(buf,pagesize=landscape(A4)).build([Paragraph('Daily Delivery Schedule '+day.isoformat(),getSampleStyleSheet()['Title']),Spacer(1,12),Table([['Executive','Source','Customer','Phone','Address','Product','Qty','Status']]+rows,repeatRows=1)]);buf.seek(0)
    return send_file(buf,mimetype='application/pdf',as_attachment=True,download_name='daily_delivery_schedule.pdf')
def excel_report(title,headers,rows):
    wb=Workbook();ws=wb.active;ws.title=title[:31];ws.append([safe_cell(v) for v in headers])
    for row in rows:ws.append([safe_cell(v) for v in row])
    buf=BytesIO();wb.save(buf);buf.seek(0);return send_file(buf,mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',as_attachment=True,download_name=title.lower().replace(' ','_')+'.xlsx')
def export_report(title,headers,rows):
    if request.args.get('format','xlsx').lower() == 'csv':
        output=StringIO();writer=csv.writer(output);writer.writerow([safe_cell(v) for v in headers]);writer.writerows([[safe_cell(v) for v in row] for row in rows])
        return send_file(BytesIO(('\ufeff'+output.getvalue()).encode('utf-8')),mimetype='text/csv; charset=utf-8',as_attachment=True,download_name=title.lower().replace(' ','_')+'.csv')
    if request.args.get('format','xlsx').lower() != 'xlsx':
        return jsonify(error='format must be csv or xlsx'),400
    return excel_report(title,headers,rows)
@bp.get('/inventory')
@role_required('ADMIN')
def inventory():
    rows=[[p.name,p.category,p.unit,float(p.stock_qty),float(p.reorder_level),'LOW' if p.stock_qty<=p.reorder_level else 'OK'] for p in Product.query.filter_by(is_active=True).order_by(Product.name).all()]
    return export_report('Inventory Status',['Product','Category','Unit','Stock','Reorder level','Status'],rows)
@bp.get('/complaints')
@role_required('ADMIN')
def complaints():
    rows=[]
    for c in Complaint.query.order_by(Complaint.created_at).all():
        user=db.session.get(User,c.user_id);hours=round((c.resolved_at-c.created_at).total_seconds()/3600,1) if c.resolved_at and c.created_at else None
        rows.append([c.complaint_id,user.name,c.subject,c.status,str(c.created_at),str(c.resolved_at or ''),hours,c.rating])
    return export_report('Complaint Summary',['ID','Customer','Subject','Status','Raised','Resolved','Hours to resolve','Rating'],rows)

@bp.get('/sales')
@role_required('ADMIN')
def sales():
    selected_date=None
    if request.args.get('date'):
        try:selected_date=date.fromisoformat(request.args['date'])
        except ValueError:return jsonify(error='date must be YYYY-MM-DD'),400
    order_query=Order.query.filter_by(status='FULFILLED').order_by(Order.created_at)
    delivery_query=Delivery.query.filter_by(status='DELIVERED').filter(Delivery.sub_id.isnot(None)).order_by(Delivery.scheduled_date)
    if selected_date:
        start,end=utc_day_bounds(selected_date)
        order_query=order_query.filter(Order.created_at>=start,Order.created_at<end)
        delivery_query=delivery_query.filter(Delivery.scheduled_date==selected_date)
    rows=[]
    for order in order_query.all():
        for item in order.items:
            rows.append([order.order_id,order.created_at.isoformat(),order.user.name,'ORDER',item.product_name,str(item.quantity),str(item.line_total)])
    for delivery in delivery_query.all():
        sub=delivery.subscription;price=sub.unit_price or sub.product.price_per_unit
        rows.append([delivery.delivery_id,delivery.scheduled_date.isoformat(),sub.user.name,'SUBSCRIPTION',sub.product.name,str(sub.quantity),str(sub.quantity*price)])
    return export_report('Sales Report',['Reference','Date','Customer','Type','Product','Quantity','Amount'],rows)

@bp.get('/monthly-revenue')
@role_required('ADMIN')
def monthly_revenue():
    rows=[]
    grouped={}
    for bill in Bill.query.order_by(Bill.billing_year,Bill.billing_month).all():
        key=(bill.billing_year,bill.billing_month)
        data=grouped.setdefault(key,[0,0,0])
        data[0]+=bill.total_amount
        data[1]+=bill.amount_paid
        data[2]+=max(0,bill.total_amount-bill.amount_paid)
    for (year,month),(billed,collected,outstanding) in sorted(grouped.items()):
        rows.append([f'{year:04d}-{month:02d}',str(billed),str(collected),str(outstanding)])
    return export_report('Monthly Revenue',['Month','Billed','Collected','Outstanding'],rows)

@bp.get('/pending-payments')
@role_required('ADMIN')
def pending_payments():
    rows=[]
    for bill in Bill.query.filter(Bill.payment_status!='PAID').order_by(
            Bill.billing_year,Bill.billing_month,Bill.user_id).all():
        outstanding=max(0,bill.total_amount-bill.amount_paid)
        if outstanding>0:
            rows.append([bill.bill_id,bill.user.name,bill.user.email,
                         f'{bill.billing_year:04d}-{bill.billing_month:02d}',str(bill.total_amount),
                         str(bill.amount_paid),str(outstanding),bill.payment_status])
    return export_report('Pending Payments',['Bill ID','Customer','Email','Billing month','Total','Paid','Outstanding','Status'],rows)

@bp.get('/inventory-movements')
@role_required('ADMIN')
def inventory_movements():
    query=db.session.query(StockMovement,Product).join(Product,Product.product_id==StockMovement.product_id).order_by(StockMovement.created_at,StockMovement.movement_id)
    try:
        start_day=date.fromisoformat(request.args['start_date']) if request.args.get('start_date') else None
        end_day=date.fromisoformat(request.args['end_date']) if request.args.get('end_date') else None
        if start_day and end_day and start_day>end_day:
            return jsonify(error='start_date cannot be after end_date'),400
        if start_day:
            start,_=utc_day_bounds(start_day)
            query=query.filter(StockMovement.created_at>=start)
        if end_day:
            _,end=utc_day_bounds(end_day)
            query=query.filter(StockMovement.created_at<end)
    except ValueError:return jsonify(error='start_date and end_date must be YYYY-MM-DD'),400
    rows=[[movement.movement_id,movement.created_at.isoformat(),product.name,
           movement.movement_type,str(movement.quantity_delta),str(movement.stock_after),
           movement.reference_type or '',movement.reference_id or '',movement.note or '']
          for movement,product in query.all()]
    return export_report('Inventory Movements',['Movement ID','Created UTC','Product','Type','Delta','Stock after','Reference type','Reference ID','Reason'],rows)

@bp.get('/delivery-performance')
@role_required('ADMIN')
def delivery_performance():
    try:
        start_day=date.fromisoformat(request.args['start_date']) if request.args.get('start_date') else None
        end_day=date.fromisoformat(request.args['end_date']) if request.args.get('end_date') else None
    except ValueError:return jsonify(error='start_date and end_date must be YYYY-MM-DD'),400
    if start_day and end_day and start_day>end_day:
        return jsonify(error='start_date cannot be after end_date'),400
    query=Delivery.query.order_by(Delivery.scheduled_date,Delivery.delivery_id)
    if start_day:query=query.filter(Delivery.scheduled_date>=start_day)
    if end_day:query=query.filter(Delivery.scheduled_date<=end_day)
    daily={}
    for delivery in query.all():
        counts=daily.setdefault(delivery.scheduled_date,[0,0,0,0])
        if delivery.status=='DELIVERED':counts[0]+=1
        elif delivery.status in ('FAILED','EXPIRED'):counts[1]+=1
        elif delivery.status=='PENDING':counts[2]+=1
        elif delivery.status=='SKIPPED':counts[3]+=1
    rows=[]
    for day,counts in sorted(daily.items()):
        delivered,missed,pending,skipped=counts
        denominator=delivered+missed
        rows.append([day.isoformat(),delivered,missed,pending,skipped,
                     f'{100*delivered/denominator:.1f}%' if denominator else '—'])
    return export_report('Delivery Performance',['Date','Delivered','Failed or expired','Pending','Skipped','Completion rate'],rows)

@bp.get('/customer-growth')
@role_required('ADMIN')
def customer_growth():
    counts={}
    for user in User.query.filter_by(role='CUSTOMER').all():
        created=user.created_at
        if created.tzinfo is None:
            created=created.replace(tzinfo=timezone.utc)
        created=created.astimezone(BUSINESS_TZ)
        label=created.strftime('%Y-%m')
        counts[label]=counts.get(label,0)+1
    rows=[[month,count] for month,count in sorted(counts.items())]
    return export_report('Customer Growth',['Month','New customers'],rows)

@bp.get('/customers')
@role_required('ADMIN')
def customers():
    rows=[[u.user_id,u.name,u.email,u.phone,u.area,'ACTIVE' if u.is_active else 'INACTIVE',u.created_at.isoformat()] for u in User.query.filter_by(role='CUSTOMER').order_by(User.name).all()]
    return export_report('Customer Report',['Customer ID','Name','Email','Phone','Area','Status','Created'],rows)

@bp.get('/billing')
@role_required('ADMIN')
def billing():
    rows=[[b.bill_id,b.user.name,b.billing_month,b.billing_year,str(b.subtotal),str(b.tax_amount),str(b.discount_amount),str(b.total_amount),str(b.amount_paid),str(max(0,b.total_amount-b.amount_paid)),b.payment_status] for b in Bill.query.order_by(Bill.billing_year,Bill.billing_month,Bill.user_id).all()]
    return export_report('Billing Report',['Bill ID','Customer','Month','Year','Subtotal','Tax','Discount','Total','Paid','Outstanding','Status'],rows)
