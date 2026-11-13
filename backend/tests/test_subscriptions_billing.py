from datetime import date,timedelta
from types import SimpleNamespace
from decimal import Decimal
from conftest import login
from extensions import db
from models import User,Product,Bill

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
def test_subscription_create_TC005(client,app):
    with app.app_context():p=Product(name='Milk',price_per_unit=50,unit='litre',category='Milk',stock_qty=10,reorder_level=2);db.session.add(p);db.session.commit();pid=p.product_id
    r=client.post('/api/subscriptions/',json={'product_id':pid,'quantity':1,'plan_type':'DAILY'},headers=login(client,'asha@test.com','Asha@1234'));assert r.status_code==201

def test_partial_then_full_payment(client,app):
    with app.app_context():u=User.query.filter_by(email='asha@test.com').first();b=Bill(user_id=u.user_id,billing_month=9,billing_year=2026,total_amount=100);db.session.add(b);db.session.commit();bid=b.bill_id
    headers=login(client);url=f'/api/bills/{bid}/payment'
    assert client.post(url,json={'amount':40},headers=headers).json['payment_status']=='PARTIAL'
    assert client.post(url,json={'amount':60},headers=headers).json['payment_status']=='PAID'
