from decimal import Decimal
from datetime import date
from threading import Barrier,Thread

import pytest

from extensions import db
from models import Product,User,DeliveryExec,Subscription,Delivery,Bill,PaymentTransaction
from conftest import login


def test_mysql_model_round_trip_and_transaction_rollback(app):
    with app.app_context():
        if db.engine.dialect.name != 'mysql':
            pytest.skip('Requires TEST_DATABASE_URL configured for MySQL 8')

        transient = Product(
            name='Rollback Milk', price_per_unit=Decimal('56.25'), unit='litre',
            category='Milk', stock_qty=Decimal('3.50'), reorder_level=Decimal('1.00'),
        )
        db.session.add(transient)
        db.session.flush()
        transient_id = transient.product_id
        db.session.rollback()
        assert db.session.get(Product, transient_id) is None

        persisted = Product(
            name='MySQL Milk', price_per_unit=Decimal('56.25'), unit='litre',
            category='Milk', stock_qty=Decimal('3.50'), reorder_level=Decimal('1.00'),
        )
        db.session.add(persisted)
        db.session.commit()
        loaded = db.session.get(Product, persisted.product_id)
        assert loaded.price_per_unit == Decimal('56.25')
        assert loaded.stock_qty == Decimal('3.50')


def test_mysql_enforces_nonnegative_inventory_constraint(app):
    from sqlalchemy.exc import IntegrityError, OperationalError
    with app.app_context():
        if db.engine.dialect.name != 'mysql':
            pytest.skip('Requires TEST_DATABASE_URL configured for MySQL 8')
        product = Product(name='Stock Guard Milk', price_per_unit=Decimal('1.00'),
                          unit='litre', category='Milk', stock_qty=Decimal('0.00'),
                          reorder_level=Decimal('0.00'))
        db.session.add(product)
        db.session.commit()
        product.stock_qty = Decimal('-1.00')
        with pytest.raises((IntegrityError, OperationalError)):
            db.session.commit()
        db.session.rollback()
        assert db.session.get(Product, product.product_id).stock_qty == Decimal('0.00')


def test_mysql_concurrent_schedule_generation_is_idempotent(app):
    from services.delivery import generate_schedule,business_today
    with app.app_context():
        if db.engine.dialect.name != 'mysql':
            pytest.skip('Requires TEST_DATABASE_URL configured for MySQL 8')
        customer=User.query.filter_by(email='asha@test.com').first()
        driver=User(name='Concurrent Driver',email='concurrent-driver@test.com',password_hash='x',role='DELIVERY',phone='1',address='x',area=customer.area)
        product=Product(name='Concurrent Milk',price_per_unit=Decimal('50'),unit='litre',category='Milk',stock_qty=Decimal('10'),reorder_level=Decimal('1'))
        db.session.add_all([driver,product]);db.session.flush();exec_row=DeliveryExec(user_id=driver.user_id,assigned_area=customer.area);db.session.add(exec_row);db.session.flush()
        sub=Subscription(user_id=customer.user_id,product_id=product.product_id,quantity=Decimal('1'),plan_type='DAILY',status='ACTIVE',start_date=date.today())
        db.session.add(sub);db.session.commit();day=business_today()
    barrier=Barrier(2);results=[];errors=[]
    def worker():
        try:
            with app.app_context():
                barrier.wait(timeout=10)
                results.append(generate_schedule(day))
        except Exception as error:errors.append(error)
    workers=[Thread(target=worker),Thread(target=worker)]
    for worker_thread in workers:worker_thread.start()
    for worker_thread in workers:worker_thread.join(timeout=20)
    assert not errors and all(not worker_thread.is_alive() for worker_thread in workers)
    assert sorted(results)==[0,1]
    with app.app_context():assert Delivery.query.filter_by(scheduled_date=day).count()==1


def test_mysql_concurrent_payment_replay_records_once(app,client):
    with app.app_context():
        if db.engine.dialect.name != 'mysql':
            pytest.skip('Requires TEST_DATABASE_URL configured for MySQL 8')
        customer=User.query.filter_by(email='asha@test.com').first()
        bill=Bill(user_id=customer.user_id,billing_month=1,billing_year=2020,total_amount=Decimal('100'))
        db.session.add(bill);db.session.commit();bill_id=bill.bill_id
    headers={**login(client),'Idempotency-Key':'concurrent-payment-test'}
    barrier=Barrier(2);statuses=[];errors=[]
    def worker():
        try:
            with app.test_client() as test_client:
                barrier.wait(timeout=10)
                response=test_client.post(f'/api/bills/{bill_id}/payment',json={'amount':'10'},headers=headers)
                statuses.append(response.status_code)
        except Exception as error:errors.append(error)
    workers=[Thread(target=worker),Thread(target=worker)]
    for worker_thread in workers:worker_thread.start()
    for worker_thread in workers:worker_thread.join(timeout=20)
    assert not errors and all(not worker_thread.is_alive() for worker_thread in workers)
    assert statuses==[200,200]
    with app.app_context():
        assert PaymentTransaction.query.filter_by(bill_id=bill_id,idempotency_key='concurrent-payment-test').count()==1
        assert db.session.get(Bill,bill_id).amount_paid==Decimal('10')
