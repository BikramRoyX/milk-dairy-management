from datetime import date,timedelta
from types import SimpleNamespace
import pytest
from conftest import login
from extensions import db
from models import User,Product,DeliveryExec,Subscription,Delivery,Notification
from services.delivery import make_qr_hash
from services.inventory import adjust_stock

def test_UT06_qr_hash_stable():
    assert make_qr_hash(1,1,date(2026,11,1))==make_qr_hash(1,1,date(2026,11,1)) and len(make_qr_hash(1,1,date(2026,11,1)))==64
def test_UT07_qr_hash_unique():
    assert make_qr_hash(1,1,date(2026,11,1))!=make_qr_hash(2,1,date(2026,11,1))
def test_UT08_stock_rejects_overdraw():
    p=SimpleNamespace(stock_qty=Decimal('5'),reorder_level=Decimal('2'),name='Milk',unit='litre')
    with pytest.raises(ValueError):adjust_stock(p,Decimal('10'))
from decimal import Decimal
def test_UT09_low_stock_notification(app):
    with app.app_context():
        admin=User.query.filter_by(role='ADMIN').first();p=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=5);db.session.add(p);db.session.commit();adjust_stock(p,6);db.session.commit();assert Notification.query.count()==1

def test_delivery_valid_and_reused_qr_TC006_TC007(client,app):
    with app.app_context():
        cust=User.query.filter_by(email='asha@test.com').first();exuser=User(name='Driver',email='driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area='North');db.session.add(exuser);db.session.flush();ex=DeliveryExec(user_id=exuser.user_id,assigned_area='North');product=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=20,reorder_level=2);db.session.add_all([ex,product]);db.session.flush();sub=Subscription(user_id=cust.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=date.today());db.session.add(sub);db.session.flush();delivery=Delivery(sub_id=sub.sub_id,exec_id=ex.exec_id,scheduled_date=date.today(),status='PENDING');db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,delivery.scheduled_date);payload={'delivery_id':delivery.delivery_id,'hash':delivery.qr_hash};did=delivery.delivery_id;db.session.commit()
        driver_headers=login(client,'driver@test.com','x')
    # bcrypt login hash must be valid; install a proper test password then authenticate.
    from routes.auth import hash_password
    with app.app_context():User.query.filter_by(email='driver@test.com').first().password_hash=hash_password('Driver1234');db.session.commit()
    driver_headers=login(client,'driver@test.com','Driver1234')
    assert client.post('/api/deliveries/verify',json=payload,headers=driver_headers).status_code==200
    assert client.post('/api/deliveries/verify',json=payload,headers=driver_headers).status_code==400

def test_invalid_qr_rejected(client,app):
    from routes.auth import hash_password
    with app.app_context():u=User(name='Driver',email='driver@test.com',password_hash=hash_password('Driver1234'),role='DELIVERY',phone='1',address='x',area='North');db.session.add(u);db.session.commit()
    assert client.post('/api/deliveries/verify',json={'delivery_id':999,'hash':'bad'},headers=login(client,'driver@test.com','Driver1234')).status_code==400
