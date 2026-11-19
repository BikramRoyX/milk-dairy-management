import calendar
from datetime import date
from types import SimpleNamespace

import pytest
from conftest import login
from extensions import db
from models import Bill, Delivery, DeliveryExec, Product, StockMovement, Subscription, User
from routes.auth import hash_password
from services.delivery import is_due


@pytest.mark.parametrize(('start_day', 'target_month', 'target_day', 'expected'), [
    (31, 2, 28, True), (31, 2, 27, False), (30, 2, 28, True),
    (29, 2, 29, True), (29, 2, 28, False), (31, 4, 30, True),
])
def test_monthly_subscription_clamps_to_last_day(start_day, target_month, target_day, expected):
    year = 2024 if start_day == 29 or target_day != 28 else 2023
    start = date(year, 1, start_day)
    target = date(year, target_month, target_day)
    sub = SimpleNamespace(status='ACTIVE', start_date=start, end_date=None, plan_type='MONTHLY')
    assert is_due(sub, target) is expected


def test_monthly_subscription_recurs_on_original_day_after_short_month():
    sub = SimpleNamespace(status='ACTIVE', start_date=date(2023, 1, 31), end_date=None,
                          plan_type='MONTHLY')
    assert is_due(sub, date(2023, 2, 28))
    assert is_due(sub, date(2023, 3, 31))
    assert not is_due(sub, date(2023, 3, 28))


def test_payment_creates_a_transaction_and_rejects_overpayment(client, app):
    with app.app_context():
        user = User.query.filter_by(email='asha@test.com').first()
        bill = Bill(user_id=user.user_id, billing_month=9, billing_year=2026, total_amount=100)
        db.session.add(bill)
        db.session.commit()
        bill_id = bill.bill_id
    headers = login(client)
    headers['Idempotency-Key'] = 'phase1-payment-1'
    response = client.post(f'/api/bills/{bill_id}/payment', json={'amount': 40, 'method': 'CASH'}, headers=headers)
    assert response.status_code == 200
    assert response.json['payment_status'] == 'PARTIAL'
    assert len(response.json['payments']) == 1
    headers['Idempotency-Key'] = 'phase1-payment-2'
    assert client.post(f'/api/bills/{bill_id}/payment', json={'amount': 61}, headers=headers).status_code == 409
    bill_response = client.get(f'/api/bills/{bill_id}', headers=headers)
    assert bill_response.status_code == 200
    assert bill_response.json['payments'][0]['amount'] == '40.00'


def test_delivery_confirmation_and_stock_ledger_are_atomic(client, app):
    from datetime import date
    from services.delivery import make_qr_hash
    with app.app_context():
        customer = User.query.filter_by(email='asha@test.com').first()
        driver_user = User(name='Driver', email='driver.phase1@test.com', password_hash=hash_password('Driver1234'),
                           role='DELIVERY', phone='1', address='Depot', area='North')
        db.session.add(driver_user)
        db.session.flush()
        executive = DeliveryExec(user_id=driver_user.user_id, assigned_area='North')
        product = Product(name='Ledger Milk', price_per_unit=50, unit='litre', category='Milk',
                          stock_qty=10, reorder_level=2)
        db.session.add_all([executive, product])
        db.session.flush()
        subscription = Subscription(user_id=customer.user_id, product_id=product.product_id,
                                    quantity=2, plan_type='DAILY', start_date=date.today())
        db.session.add(subscription)
        db.session.flush()
        from services.delivery import qr_expiry
        day = date.today()
        expiry = qr_expiry(day)
        delivery = Delivery(sub_id=subscription.sub_id, exec_id=executive.exec_id,
                            scheduled_date=day, status='PENDING', qr_nonce='phase1-test-nonce',
                            qr_expires_at=expiry)
        db.session.add(delivery)
        db.session.flush()
        delivery.qr_hash = make_qr_hash(delivery.delivery_id, delivery.sub_id, day,
                                        delivery.qr_nonce, expiry, customer.user_id)
        delivery_id, payload = delivery.delivery_id, delivery.qr_hash
        product_id = product.product_id
        db.session.commit()
    headers = login(client, 'driver.phase1@test.com', 'Driver1234')
    result = client.post('/api/deliveries/verify', json={'delivery_id': delivery_id, 'hash': payload}, headers=headers)
    assert result.status_code == 200
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == 8
        movement = StockMovement.query.filter_by(movement_type='DELIVERY', reference_id=delivery_id).one()
        assert movement.quantity_delta == -2
    assert client.post('/api/deliveries/verify', json={'delivery_id': delivery_id, 'hash': payload}, headers=headers).status_code == 409


def test_login_attempts_are_limited(client):
    for _ in range(5):
        assert client.post('/api/auth/login', json={'email': 'limit@test.com', 'password': 'wrong'}).status_code == 401
    assert client.post('/api/auth/login', json={'email': 'limit@test.com', 'password': 'wrong'}).status_code == 429


def test_password_reset_request_does_not_disclose_account_existence(client):
    known = client.post('/api/auth/password-reset/request', json={'email': 'asha@test.com'})
    unknown = client.post('/api/auth/password-reset/request', json={'email': 'no-one@test.com'})
    assert known.status_code == unknown.status_code == 202
    assert known.json == unknown.json
