from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from sqlalchemy.exc import IntegrityError

from extensions import db
from conftest import login
from models import (Bill, Delivery, DeliveryExec, PaymentTransaction, Product,
                    StockMovement, Subscription, User)
from services.inventory import adjust_stock
from services.delivery import business_today, generate_schedule


def _require_postgres():
    if db.engine.dialect.name != 'postgresql':
        pytest.skip('Requires TEST_DATABASE_URL pointing to a disposable PostgreSQL *_test database')


def test_postgres_timestamps_round_trip_as_utc_instants(app):
    with app.app_context():
        _require_postgres()
        customer = User.query.filter_by(email='asha@test.com').one()
        customer.created_at = datetime(2030, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        db.session.commit()
        db.session.expire(customer, ['created_at'])
        assert customer.created_at == datetime(2029, 12, 31, 18, 30, tzinfo=timezone.utc)
        assert customer.created_at.tzinfo == timezone.utc


def test_postgres_model_constraints_and_rollback(app):
    with app.app_context():
        _require_postgres()
        product = Product(name='Rollback Milk', price_per_unit=Decimal('55.25'), unit='litre',
                          category='Milk', stock_qty=Decimal('4.50'), reorder_level=Decimal('1.00'))
        db.session.add(product)
        db.session.flush()
        product_id = product.product_id
        db.session.rollback()
        assert db.session.get(Product, product_id) is None

        invalid = Product(name='Negative Stock', price_per_unit=Decimal('10.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('-1.00'), reorder_level=Decimal('0.00'))
        db.session.add(invalid)
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()
        assert Product.query.filter_by(name='Negative Stock').count() == 0

        customer = User.query.filter_by(email='asha@test.com').one()
        db.session.add(Subscription(user_id=customer.user_id, product_id=999999,
                                    quantity=Decimal('1.00'), plan_type='DAILY', start_date=date.today()))
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()


def test_postgres_unique_delivery_and_invoice_guards(app):
    with app.app_context():
        _require_postgres()
        customer = User.query.filter_by(email='asha@test.com').one()
        product = Product(name='Unique Milk', price_per_unit=Decimal('40.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('20.00'), reorder_level=Decimal('2.00'))
        db.session.add(product)
        db.session.flush()
        subscription = Subscription(user_id=customer.user_id, product_id=product.product_id,
                                    quantity=Decimal('1.00'), plan_type='DAILY', start_date=date.today())
        db.session.add(subscription)
        db.session.flush()
        delivery = Delivery(sub_id=subscription.sub_id, scheduled_date=date.today(), status='PENDING')
        db.session.add(delivery)
        db.session.commit()

        db.session.add(Delivery(sub_id=subscription.sub_id, scheduled_date=date.today(), status='PENDING'))
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()
        assert Delivery.query.filter_by(sub_id=subscription.sub_id, scheduled_date=date.today()).count() == 1

        db.session.add(Bill(user_id=customer.user_id, billing_month=1, billing_year=2035,
                            total_amount=Decimal('10.00')))
        db.session.commit()
        db.session.add(Bill(user_id=customer.user_id, billing_month=1, billing_year=2035,
                            total_amount=Decimal('10.00')))
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()
        assert Bill.query.filter_by(user_id=customer.user_id, billing_month=1, billing_year=2035).count() == 1


def test_postgres_inventory_row_lock_prevents_oversell(app):
    with app.app_context():
        _require_postgres()
        product = Product(name='Concurrent Milk', price_per_unit=Decimal('30.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('10.00'), reorder_level=Decimal('2.00'))
        db.session.add(product)
        db.session.commit()
        product_id = product.product_id

    barrier = Barrier(2)
    outcomes = []
    errors = []

    def worker():
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                product_row = db.session.get(Product, product_id)
                adjust_stock(product_row, Decimal('7.00'), movement_type='DELIVERY')
                db.session.commit()
                outcomes.append('committed')
            except ValueError:
                db.session.rollback()
                outcomes.append('insufficient')
            except Exception as error:  # preserve thread failures for an explicit assertion
                db.session.rollback()
                errors.append(repr(error))

    threads = [Thread(target=worker), Thread(target=worker)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert not errors, errors
    assert all(not thread.is_alive() for thread in threads)
    assert sorted(outcomes) == ['committed', 'insufficient']

    with app.app_context():
        product = db.session.get(Product, product_id)
        assert product.stock_qty == Decimal('3.00')
        assert StockMovement.query.filter_by(product_id=product_id).count() == 1


def test_postgres_concurrent_schedule_generation_is_idempotent(app):
    with app.app_context():
        _require_postgres()
        customer = User.query.filter_by(email='asha@test.com').one()
        executive_user = User(name='Postgres Driver', email='pg-driver@test.com', password_hash='x',
                              role='DELIVERY', phone='1', address='x', area=customer.area)
        product = Product(name='Schedule Milk', price_per_unit=Decimal('42.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('10.00'), reorder_level=Decimal('1.00'))
        db.session.add_all([executive_user, product])
        db.session.flush()
        db.session.add(DeliveryExec(user_id=executive_user.user_id, assigned_area=customer.area))
        subscription = Subscription(user_id=customer.user_id, product_id=product.product_id,
                                    quantity=Decimal('1.00'), plan_type='DAILY', start_date=business_today())
        db.session.add(subscription)
        db.session.commit()
        scheduled_day = business_today()

    barrier = Barrier(2)
    counts = []
    errors = []

    def worker():
        try:
            with app.app_context():
                barrier.wait(timeout=10)
                counts.append(generate_schedule(scheduled_day))
        except Exception as error:
            errors.append(repr(error))

    threads = [Thread(target=worker), Thread(target=worker)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert not errors, errors
    assert all(not thread.is_alive() for thread in threads)
    assert sorted(counts) == [0, 1]
    with app.app_context():
        assert Delivery.query.filter_by(scheduled_date=scheduled_day).count() == 1


def test_postgres_concurrent_monthly_billing_is_unique(app):
    from routes.billing import generate_bill

    with app.app_context():
        _require_postgres()
        customer = User.query.filter_by(email='asha@test.com').one()
        product = Product(name='Billing Milk', price_per_unit=Decimal('45.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('10.00'), reorder_level=Decimal('1.00'))
        db.session.add(product)
        db.session.flush()
        subscription = Subscription(user_id=customer.user_id, product_id=product.product_id,
                                    quantity=Decimal('1.00'), unit_price=Decimal('45.00'),
                                    plan_type='DAILY', start_date=business_today())
        db.session.add(subscription)
        db.session.flush()
        delivery_day = business_today()
        db.session.add(Delivery(sub_id=subscription.sub_id, scheduled_date=delivery_day,
                                status='DELIVERED'))
        db.session.commit()
        customer_id = customer.user_id
        month, year = delivery_day.month, delivery_day.year

    barrier = Barrier(2)
    results = []
    errors = []

    def worker():
        try:
            with app.app_context():
                barrier.wait(timeout=10)
                customer = db.session.get(User, customer_id)
                bill = generate_bill(customer, month, year)
                db.session.commit()
                results.append(bill.bill_id if bill else None)
        except Exception as error:
            errors.append(repr(error))
            with app.app_context():
                db.session.rollback()

    threads = [Thread(target=worker), Thread(target=worker)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert not errors, errors
    assert all(not thread.is_alive() for thread in threads)
    assert sum(result is not None for result in results) == 1
    with app.app_context():
        assert Bill.query.filter_by(user_id=customer_id, billing_month=month,
                                    billing_year=year).count() == 1


def test_postgres_concurrent_payment_replay_records_once(app, client):
    with app.app_context():
        _require_postgres()
        customer = User.query.filter_by(email='asha@test.com').one()
        bill = Bill(user_id=customer.user_id, billing_month=1, billing_year=2036,
                    total_amount=Decimal('100.00'))
        db.session.add(bill)
        db.session.commit()
        bill_id = bill.bill_id

    headers = {**login(client), 'Idempotency-Key': 'pg-concurrent-payment'}
    barrier = Barrier(2)
    statuses = []
    errors = []

    def worker():
        try:
            with app.test_client() as test_client:
                barrier.wait(timeout=10)
                response = test_client.post(f'/api/bills/{bill_id}/payment', json={'amount': '10.00'},
                                            headers=headers)
                statuses.append(response.status_code)
        except Exception as error:
            errors.append(repr(error))

    threads = [Thread(target=worker), Thread(target=worker)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert not errors, errors
    assert all(not thread.is_alive() for thread in threads)
    assert statuses == [200, 200]
    with app.app_context():
        assert PaymentTransaction.query.filter_by(bill_id=bill_id,
                                                  idempotency_key='pg-concurrent-payment').count() == 1
        assert db.session.get(Bill, bill_id).amount_paid == Decimal('10.00')
