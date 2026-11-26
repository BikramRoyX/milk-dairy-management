from datetime import date,timedelta,datetime,timezone
from types import SimpleNamespace
from decimal import Decimal
from conftest import login
from extensions import db
from models import User,Product,Bill,Order,OrderItem,Notification,Delivery

def test_UT03_daily_subscription_due():
    from services.delivery import is_due
    assert is_due(SimpleNamespace(status='ACTIVE',start_date=date.today(),end_date=None,plan_type='DAILY'),date.today())
def test_UT04_paused_not_due():
    from services.delivery import is_due
    assert not is_due(SimpleNamespace(status='PAUSED',start_date=date.today(),end_date=None,plan_type='DAILY'),date.today())
def test_UT05_weekly_matching_weekday():
    from services.delivery import is_due
    start=date.today();s=SimpleNamespace(status='ACTIVE',start_date=start,end_date=None,plan_type='WEEKLY')
    assert is_due(s,start+timedelta(days=7)) and not is_due(s,start+timedelta(days=3))

def test_monthly_subscription_clamps_month_end_and_respects_end_date():
    from services.delivery import is_due
    subscription=SimpleNamespace(status='ACTIVE',start_date=date(2026,1,31),end_date=date(2026,2,28),plan_type='MONTHLY')
    assert is_due(subscription,date(2026,2,28))
    subscription.end_date=date(2026,2,27)
    assert not is_due(subscription,date(2026,2,28))
    subscription.end_date=None
    assert is_due(subscription,date(2026,3,31))

def test_month_billing_uses_asia_kolkata_boundaries():
    from routes.billing import _business_month_utc_bounds
    start,end=_business_month_utc_bounds(2,2026)
    assert start==datetime(2026,1,31,18,30,tzinfo=timezone.utc)
    assert end==datetime(2026,2,28,18,30,tzinfo=timezone.utc)

def test_bill_uses_fulfilled_records_and_is_retry_safe(app):
    from routes.billing import generate_bill
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        product=Product(name='Billed Milk',price_per_unit=Decimal('30'),unit='litre',category='Milk',stock_qty=10,reorder_level=1)
        db.session.add(product);db.session.flush()
        order=Order(user_id=customer.user_id,idempotency_key='timezone-bill-order',status='FULFILLED',
                    subtotal=Decimal('60'),tax_amount=Decimal('0'),discount_amount=Decimal('0'),total_amount=Decimal('60'),
                    created_at=datetime(2026,1,31,10,0))
        db.session.add(order);db.session.flush()
        order_item=OrderItem(order_id=order.order_id,product_id=product.product_id,product_name=product.name,
                             unit=product.unit,quantity=Decimal('2'),unit_price=Decimal('30'),line_total=Decimal('60'))
        db.session.add(order_item);db.session.flush()
        db.session.add(Delivery(order_item_id=order_item.item_id,scheduled_date=date(2026,2,1),
                                status='DELIVERED',confirmed_at=datetime(2026,2,1,7,0)))
        db.session.commit()
        bill=generate_bill(customer,2,2026)
        assert bill is not None and bill.total_amount==Decimal('60')
        assert bill.items[0].service_date==date(2026,2,1)
        db.session.commit()
        assert Notification.query.filter_by(user_id=customer.user_id,subject='Invoice ready').count()==1
        assert generate_bill(customer,2,2026) is None

def test_schedule_generation_is_safe_to_retry(app):
    from models import Delivery,DeliveryExec,Subscription
    from services.delivery import generate_schedule,business_today
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Driver',email='schedule-driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Schedule Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=20,reorder_level=2)
        db.session.add_all([driver,product]);db.session.flush()
        db.session.add(DeliveryExec(user_id=driver.user_id,assigned_area=customer.area))
        subscription=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,
                                  plan_type='DAILY',status='ACTIVE',start_date=date.today())
        db.session.add(subscription);db.session.commit()
        scheduled=business_today()+timedelta(days=1)
        assert generate_schedule(scheduled)==1
        assert generate_schedule(scheduled)==0
        deliveries=Delivery.query.filter_by(sub_id=subscription.sub_id,scheduled_date=scheduled).all()
        assert len(deliveries)==1 and len(deliveries[0].qr_hash)==64

def test_pause_closes_prebuilt_route_and_resume_generates_next_due_day(client,app):
    from models import Delivery,DeliveryExec,Subscription
    from services.delivery import generate_schedule,business_today
    with app.app_context():
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Pause Driver',email='pause-driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Pause Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=2)
        db.session.add_all([driver,product]);db.session.flush();db.session.add(DeliveryExec(user_id=driver.user_id,assigned_area=customer.area))
        subscription=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=business_today())
        db.session.add(subscription);db.session.commit();sub_id=subscription.sub_id;user_id=customer.user_id
        day=business_today()+timedelta(days=1)
        assert generate_schedule(day)==1
    customer_headers=login(client,'asha@test.com','Asha@1234')
    assert client.patch(f'/api/subscriptions/{sub_id}/pause',json={},headers=customer_headers).status_code==200
    with app.app_context():
        paused_delivery=Delivery.query.filter_by(sub_id=sub_id,scheduled_date=day).first()
        assert paused_delivery.status=='SKIPPED' and paused_delivery.qr_hash is None
        assert generate_schedule(day+timedelta(days=1))==0
    assert client.patch(f'/api/subscriptions/{sub_id}/resume',json={},headers=customer_headers).status_code==200
    with app.app_context():assert generate_schedule(day+timedelta(days=1))==1

def test_subscription_create_TC005(client,app):
    with app.app_context():p=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=2);db.session.add(p);db.session.commit();pid=p.product_id
    r=client.post('/api/subscriptions/',json={'product_id':pid,'quantity':1,'plan_type':'DAILY'},headers=login(client,'asha@test.com','Asha@1234'));assert r.status_code==201

def test_partial_then_full_payment(client,app):
    with app.app_context():u=User.query.filter_by(email='asha@test.com').first();b=Bill(user_id=u.user_id,billing_month=9,billing_year=2026,total_amount=100);db.session.add(b);db.session.commit();bid=b.bill_id
    headers=login(client);url=f'/api/bills/{bid}/payment'
    first=client.post(url,json={'amount':40},headers={**headers,'Idempotency-Key':'pay-1'})
    assert first.json['payment_status']=='PARTIAL'
    replay=client.post(url,json={'amount':40},headers={**headers,'Idempotency-Key':'pay-1'})
    assert replay.status_code==200 and replay.json['amount_paid']=='40.00'
    assert client.post(url,json={'amount':60},headers={**headers,'Idempotency-Key':'pay-2'}).json['payment_status']=='PAID'
