import hashlib,hmac,os
from datetime import date
from extensions import db
from models import Subscription,Delivery,DeliveryExec

def make_qr_hash(delivery_id,sub_id,scheduled_date):
    secret=os.getenv('QR_SECRET','local-only-change-me-too').encode();message=f'{delivery_id}|{sub_id}|{scheduled_date.isoformat()}'.encode()
    return hmac.new(secret,message,hashlib.sha256).hexdigest()
def is_due(sub,day):
    if sub.status!='ACTIVE' or sub.start_date>day or (sub.end_date and sub.end_date<day):return False
    if sub.plan_type=='DAILY':return True
    if sub.plan_type=='WEEKLY':return sub.start_date.weekday()==day.weekday()
    return sub.start_date.day==day.day
def generate_schedule(day):
    created=0
    for sub in Subscription.query.filter_by(status='ACTIVE').all():
        if not is_due(sub,day) or Delivery.query.filter_by(sub_id=sub.sub_id,scheduled_date=day).first():continue
        executives=DeliveryExec.query.filter_by(assigned_area=sub.user.area,is_active=True).all()
        if not executives:continue
        executive=min(executives,key=lambda e:Delivery.query.filter_by(exec_id=e.exec_id,scheduled_date=day).count())
        delivery=Delivery(sub_id=sub.sub_id,exec_id=executive.exec_id,scheduled_date=day,status='PENDING');db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,day);created+=1
    db.session.commit();return created
