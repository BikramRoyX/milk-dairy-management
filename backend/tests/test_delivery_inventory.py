from datetime import date,timedelta,datetime,timezone
from types import SimpleNamespace
from decimal import Decimal
import pytest
from conftest import login
from extensions import db
from models import User,Product,DeliveryExec,Subscription,Delivery,Notification,AuditLog,StockMovement
from services.delivery import make_qr_hash,expire_missed_deliveries,business_today,qr_expiry
from services.inventory import adjust_stock,add_stock

def test_UT06_qr_hash_stable(app):
    with app.app_context():
        signature=make_qr_hash(1,1,date(2026,11,1))
        assert signature==make_qr_hash(1,1,date(2026,11,1)) and len(signature)==64
        old_utc_naive=datetime(2026,11,1,18,29,59)
        postgres_aware=old_utc_naive.replace(tzinfo=timezone.utc)
        assert make_qr_hash(1,1,date(2026,11,1),'nonce',old_utc_naive,10)==make_qr_hash(
            1,1,date(2026,11,1),'nonce',postgres_aware,10)
def test_UT07_qr_hash_unique(app):
    with app.app_context():
        assert make_qr_hash(1,1,date(2026,11,1))!=make_qr_hash(2,1,date(2026,11,1))
        assert make_qr_hash(1,1,date(2026,11,1),customer_id=10)!=make_qr_hash(1,1,date(2026,11,1),customer_id=11)
def test_UT08_stock_rejects_overdraw():
    p=SimpleNamespace(stock_qty=Decimal('5'),reorder_level=Decimal('2'),name='Milk',unit='litre')
    with pytest.raises(ValueError):adjust_stock(p,Decimal('10'))
def test_UT09_low_stock_notification(app):
    with app.app_context():
        admin=User.query.filter_by(role='ADMIN').first();p=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=5);db.session.add(p);db.session.commit();adjust_stock(p,6);db.session.commit();assert Notification.query.count()==1

def test_delivery_valid_and_reused_qr_TC006_TC007(client,app):
    with app.app_context():
        cust=User.query.filter_by(email='asha@test.com').first();exuser=User(name='Driver',email='driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area='North');db.session.add(exuser);db.session.flush();ex=DeliveryExec(user_id=exuser.user_id,assigned_area='North');product=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=20,reorder_level=2);db.session.add_all([ex,product]);db.session.flush();day=business_today();sub=Subscription(user_id=cust.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=day);db.session.add(sub);db.session.flush();expiry=qr_expiry(day);delivery=Delivery(sub_id=sub.sub_id,exec_id=ex.exec_id,scheduled_date=day,status='PENDING',qr_nonce='test-nonce',qr_expires_at=expiry);db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,delivery.scheduled_date,delivery.qr_nonce,expiry);payload={'delivery_id':delivery.delivery_id,'hash':delivery.qr_hash};did=delivery.delivery_id;driver_user_id=exuser.user_id;exec_id=ex.exec_id;product_id=product.product_id;db.session.commit()
        driver_headers=login(client,'driver@test.com','x')
    # bcrypt login hash must be valid; install a proper test password then authenticate.
    from routes.auth import hash_password
    with app.app_context():User.query.filter_by(email='driver@test.com').first().password_hash=hash_password('Driver1234');db.session.commit()
    driver_headers=login(client,'driver@test.com','Driver1234')
    assert client.post('/api/deliveries/verify',json=payload,headers=driver_headers).status_code==200
    with app.app_context():
        delivered=db.session.get(Delivery,did)
        assert delivered.status=='DELIVERED' and delivered.confirmed_at is not None and delivered.exec_id==exec_id
        assert AuditLog.query.filter_by(actor_user_id=driver_user_id,action='delivery.verify',entity_id=str(did)).first()
        assert StockMovement.query.filter_by(reference_type='delivery',reference_id=did).count()==1
    assert client.post('/api/deliveries/verify',json=payload,headers=driver_headers).status_code==409

def test_invalid_qr_rejected(client,app):
    from routes.auth import hash_password
    with app.app_context():u=User(name='Driver',email='driver@test.com',password_hash=hash_password('Driver1234'),role='DELIVERY',phone='1',address='x',area='North');db.session.add(u);db.session.commit()
    assert client.post('/api/deliveries/verify',json={'delivery_id':999,'hash':'bad'},headers=login(client,'driver@test.com','Driver1234')).status_code==409

def test_future_delivery_qr_cannot_be_verified_early(client,app):
    from routes.auth import hash_password
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Future Driver',email='future-driver@test.com',password_hash=hash_password('Driver1234'),role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Future Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=1)
        db.session.add_all([driver,product]);db.session.flush();executive=DeliveryExec(user_id=driver.user_id,assigned_area=customer.area);db.session.add(executive);db.session.flush()
        day=business_today()+timedelta(days=1);sub=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=day)
        db.session.add(sub);db.session.flush();expiry=qr_expiry(day);delivery=Delivery(sub_id=sub.sub_id,exec_id=executive.exec_id,scheduled_date=day,status='PENDING',qr_nonce='future-nonce',qr_expires_at=expiry)
        db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,day,delivery.qr_nonce,expiry,customer.user_id)
        payload={'delivery_id':delivery.delivery_id,'hash':delivery.qr_hash};delivery_id=delivery.delivery_id;product_id=product.product_id;db.session.commit()
    response=client.post('/api/deliveries/verify',json=payload,headers=login(client,'future-driver@test.com','Driver1234'))
    assert response.status_code==409
    with app.app_context():
        assert db.session.get(Delivery,delivery_id).status=='PENDING'
        assert db.session.get(Product,product_id).stock_qty==10

def test_failed_delivery_records_exception_without_stock_deduction(client,app):
    from routes.auth import hash_password
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Failure Driver',email='failure-driver@test.com',password_hash=hash_password('Driver1234'),role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Failure Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=1)
        db.session.add_all([driver,product]);db.session.flush();executive=DeliveryExec(user_id=driver.user_id,assigned_area=customer.area);db.session.add(executive);db.session.flush()
        day=business_today();sub=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=day)
        db.session.add(sub);db.session.flush();delivery=Delivery(sub_id=sub.sub_id,exec_id=executive.exec_id,scheduled_date=day,status='PENDING',qr_nonce='failed-delivery',qr_expires_at=qr_expiry(day))
        db.session.add(delivery);db.session.commit();delivery_id=delivery.delivery_id;product_id=product.product_id;customer_id=customer.user_id
    headers=login(client,'failure-driver@test.com','Driver1234')
    assert client.post(f'/api/deliveries/{delivery_id}/fail',json={'reason':'Customer unavailable'},headers=headers).status_code==200
    assert client.post(f'/api/deliveries/{delivery_id}/fail',json={'reason':'Retry'},headers=headers).status_code==409
    with app.app_context():
        assert db.session.get(Delivery,delivery_id).status=='FAILED'
        assert db.session.get(Product,product_id).stock_qty==10
        assert Notification.query.filter_by(user_id=customer_id,subject='Delivery exception reported').count()==1

def test_delivery_stock_failure_rolls_back_and_can_retry(client,app):
    from routes.auth import hash_password
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Retry Driver',email='retry-driver@test.com',password_hash=hash_password('Driver1234'),role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Retry Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=0,reorder_level=2)
        db.session.add_all([driver,product]);db.session.flush()
        executive=DeliveryExec(user_id=driver.user_id,assigned_area=customer.area);db.session.add(executive);db.session.flush()
        day=business_today();sub=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=day)
        db.session.add(sub);db.session.flush();expiry=qr_expiry(day)
        delivery=Delivery(sub_id=sub.sub_id,exec_id=executive.exec_id,scheduled_date=day,status='PENDING',qr_nonce='retry-nonce',qr_expires_at=expiry)
        db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,day,delivery.qr_nonce,expiry)
        payload={'delivery_id':delivery.delivery_id,'hash':delivery.qr_hash};delivery_id=delivery.delivery_id;product_id=product.product_id;db.session.commit()
    headers=login(client,'retry-driver@test.com','Driver1234')
    assert client.post('/api/deliveries/verify',json=payload,headers=headers).status_code==409
    with app.app_context():
        product=db.session.get(Product,product_id);assert product.stock_qty==0
        assert db.session.get(Delivery,delivery_id).status=='PENDING'
        add_stock(product,Decimal('1'));db.session.commit()
    assert client.post('/api/deliveries/verify',json=payload,headers=headers).status_code==200
    with app.app_context():
        assert db.session.get(Product,product_id).stock_qty==0
        assert db.session.get(Delivery,delivery_id).status=='DELIVERED'

def test_pending_delivery_is_closed_as_missed(app):
    from models import DeliveryExec,Subscription
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Missed Driver',email='missed-driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Missed Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=2)
        db.session.add_all([driver,product]);db.session.flush();executive=DeliveryExec(user_id=driver.user_id,assigned_area=customer.area);db.session.add(executive);db.session.flush()
        sub=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=date.today()-timedelta(days=2))
        db.session.add(sub);db.session.flush();delivery=Delivery(sub_id=sub.sub_id,exec_id=executive.exec_id,scheduled_date=business_today()-timedelta(days=1),status='PENDING',qr_hash='a'*64,qr_nonce='missed',qr_expires_at=datetime.now(timezone.utc)-timedelta(hours=1))
        db.session.add(delivery);db.session.commit();delivery_id=delivery.delivery_id
        assert expire_missed_deliveries(business_today())==1
        row=db.session.get(Delivery,delivery_id)
        assert row.status=='EXPIRED' and row.qr_hash is None and 'elapsed' in row.exception_reason

def test_email_notification_is_sent_after_commit_and_discarded_on_rollback(app,monkeypatch):
    import services.notifications as notifications
    sent=[]
    monkeypatch.setattr(notifications,'send_email',lambda address,subject,message: sent.append((address,subject,message)))
    with app.app_context():
        app.config['SMTP_HOST']='smtp.test'
        customer=User.query.filter_by(email='asha@test.com').first()
        notifications.notify_user(customer,'Committed notice','Committed body',email=True)
        assert sent==[]
        db.session.commit()
        assert len(sent)==1 and sent[0][0]==customer.email
        notifications.notify_user(customer,'Rolled back notice','Rolled back body',email=True)
        db.session.rollback()
        assert len(sent)==1
