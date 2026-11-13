from flask import Blueprint,request,jsonify,send_file
from datetime import date
from io import BytesIO
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4,landscape
from reportlab.platypus import SimpleDocTemplate,Table,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from models import Delivery,DeliveryExec,Product,Complaint,User
from extensions import db
from . import role_required
bp=Blueprint('reports',__name__,url_prefix='/api/reports')
@bp.get('/delivery-schedule')
@role_required('ADMIN')
def delivery_schedule():
    try:day=date.fromisoformat(request.args.get('date',date.today().isoformat()))
    except ValueError:return jsonify(error='Invalid date'),400
    rows=[]
    for d in Delivery.query.filter_by(scheduled_date=day).order_by(Delivery.exec_id).all():
        ex=db.session.get(DeliveryExec,d.exec_id) if d.exec_id else None;s=d.subscription
        rows.append([ex.user.name if ex else 'Unassigned',s.user.name,s.user.phone,s.user.address,s.product.name,str(s.quantity),d.status])
    buf=BytesIO();SimpleDocTemplate(buf,pagesize=landscape(A4)).build([Paragraph('Daily Delivery Schedule '+day.isoformat(),getSampleStyleSheet()['Title']),Spacer(1,12),Table([['Executive','Customer','Phone','Address','Product','Qty','Status']]+rows,repeatRows=1)]);buf.seek(0)
    return send_file(buf,mimetype='application/pdf',as_attachment=True,download_name='daily_delivery_schedule.pdf')
def excel_report(title,headers,rows):
    wb=Workbook();ws=wb.active;ws.title=title[:31];ws.append(headers)
    for row in rows:ws.append(row)
    buf=BytesIO();wb.save(buf);buf.seek(0);return send_file(buf,mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',as_attachment=True,download_name=title.lower().replace(' ','_')+'.xlsx')
@bp.get('/inventory')
@role_required('ADMIN')
def inventory():
    rows=[[p.name,p.category,p.unit,float(p.stock_qty),float(p.reorder_level),'LOW' if p.stock_qty<=p.reorder_level else 'OK'] for p in Product.query.filter_by(is_active=True).order_by(Product.name).all()]
    return excel_report('Inventory Status',['Product','Category','Unit','Stock','Reorder level','Status'],rows)
@bp.get('/complaints')
@role_required('ADMIN')
def complaints():
    rows=[]
    for c in Complaint.query.order_by(Complaint.created_at).all():
        user=db.session.get(User,c.user_id);hours=round((c.resolved_at-c.created_at).total_seconds()/3600,1) if c.resolved_at and c.created_at else None
        rows.append([c.complaint_id,user.name,c.subject,c.status,str(c.created_at),str(c.resolved_at or ''),hours,c.rating])
    return excel_report('Complaint Summary',['ID','Customer','Subject','Status','Raised','Resolved','Hours to resolve','Rating'],rows)
