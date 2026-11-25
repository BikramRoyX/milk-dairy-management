from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from conftest import login
from extensions import db
from models import Delivery, DeliveryExec, Notification, Order, Product, StockMovement, Subscription, Supplier, User


def test_logout_revokes_access_token(client):
    headers = login(client, 'asha@test.com', 'Asha@1234')
    assert client.post('/api/auth/logout', headers=headers).status_code == 200
    assert client.get('/api/customers/me', headers=headers).status_code == 401


def test_password_reset_is_one_time_and_invalidates_old_tokens(client, app, monkeypatch):
    prior_token = login(client, 'asha@test.com', 'Asha@1234')
    app.config['SMTP_HOST'] = 'smtp.test.invalid'
    app.config['FRONTEND_ORIGIN'] = 'https://milkroute.example.test'
    sent = []
    monkeypatch.setattr('routes.auth.send_email', lambda address, subject, message: sent.append(message))
    response = client.post('/api/auth/password-reset/request', json={'email': 'asha@test.com'})
    assert response.status_code == 202 and len(sent) == 1
    link = next(line for line in sent[0].splitlines() if line.startswith('https://'))
    assert urlsplit(link).path == '/login'
    token = parse_qs(urlsplit(link).fragment).get('reset_token', [None])[0]
    assert parse_qs(urlsplit(link).fragment).get('email') == ['asha@test.com']
    assert token and token not in sent[0].replace(link, '')
    confirm = client.post('/api/auth/password-reset/confirm', json={
        'token': token, 'password': 'FreshPass123',
    })
    assert confirm.status_code == 200
    assert client.post('/api/auth/password-reset/confirm', json={
        'token': token, 'password': 'OtherPass123',
    }).status_code == 400
    assert client.get('/api/customers/me', headers=prior_token).status_code == 401
    assert client.post('/api/auth/login', json={
        'email': 'asha@test.com', 'password': 'FreshPass123',
    }).status_code == 200


def test_password_reset_email_failure_does_not_reveal_account_existence(client, app, monkeypatch):
    app.config['SMTP_HOST'] = 'smtp.test.invalid'
    app.config['FRONTEND_ORIGIN'] = 'https://milkroute.example.test'

    def fail_delivery(*_args, **_kwargs):
        raise OSError('simulated SMTP outage')

    monkeypatch.setattr('routes.auth.send_email', fail_delivery)
    known = client.post('/api/auth/password-reset/request', json={'email': 'asha@test.com'})
    unknown = client.post('/api/auth/password-reset/request', json={'email': 'nobody@test.com'})
    assert known.status_code == unknown.status_code == 202
    assert known.json == unknown.json


def test_login_attempts_are_rate_limited(client, app):
    app.config['LOGIN_MAX_ATTEMPTS'] = 2
    for _ in range(2):
        assert client.post('/api/auth/login', json={
            'email': 'asha@test.com', 'password': 'wrong',
        }).status_code == 401
    limited = client.post('/api/auth/login', json={
        'email': 'asha@test.com', 'password': 'wrong',
    })
    assert limited.status_code == 429 and limited.headers.get('Retry-After')


def test_customer_address_is_owner_scoped(client):
    customer = login(client, 'asha@test.com', 'Asha@1234')
    created = client.post('/api/customers/me/addresses', headers=customer, json={
        'label': 'Work', 'address': 'Office road', 'area': 'North', 'phone': '999',
    })
    assert created.status_code == 201
    assert client.patch(f"/api/customers/me/addresses/{created.json['address_id']}",
                        headers=login(client), json={'label': 'Hijack'}).status_code == 403


def test_order_prices_server_side_and_idempotency(client, app):
    with app.app_context():
        product = Product(name='Milk', price_per_unit=Decimal('55.00'), unit='litre',
                          category='Milk', stock_qty=Decimal('5'), reorder_level=Decimal('1'))
        db.session.add(product)
        db.session.commit()
        product_id = product.product_id
    headers = {**login(client, 'asha@test.com', 'Asha@1234'), 'Idempotency-Key': 'order-once'}
    payload = {'items': [{'product_id': product_id, 'quantity': 2}]}
    first = client.post('/api/orders/', headers=headers, json=payload)
    replay = client.post('/api/orders/', headers=headers, json=payload)
    assert first.status_code == 201 and replay.status_code == 200
    assert replay.json['idempotent_replay'] is True
    assert first.json['total_amount'] == '110.00'
    assert first.json['assignment_status'] == 'AWAITING_ASSIGNMENT'
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == Decimal('3.00')


def test_customer_can_cancel_only_own_future_order_and_restore_stock_once(client, app):
    from services.delivery import business_today
    from routes.auth import hash_password
    from datetime import timedelta
    with app.app_context():
        product = Product(name='Curd', price_per_unit=Decimal('40'), unit='pack', category='Dairy',
                          stock_qty=Decimal('5'), reorder_level=Decimal('1'))
        db.session.add(product)
        db.session.commit()
        product_id = product.product_id
        customer = User.query.filter_by(email='asha@test.com').one()
        other = User(name='Other Customer', email='other@test.com', password_hash=hash_password('OtherUser123'),
                     role='CUSTOMER', phone='222', address='Other street', area=customer.area)
        db.session.add(other)
        db.session.commit()
        other_id = other.user_id
    future_date = (business_today() + timedelta(days=1)).isoformat()
    owner = login(client, 'asha@test.com', 'Asha@1234')
    other_headers = login(client, 'other@test.com', 'OtherUser123')
    placed = client.post('/api/orders/', headers={**owner, 'Idempotency-Key': 'future-cancel'}, json={
        'delivery_date': future_date, 'items': [{'product_id': product_id, 'quantity': 2}],
    })
    assert placed.status_code == 201
    order_id = placed.json['order_id']
    assert placed.json['assignment_status'] == 'AWAITING_ASSIGNMENT'
    assert client.patch(f'/api/orders/{order_id}/status', headers=other_headers,
                        json={'status': 'CANCELLED'}).status_code == 403
    cancelled = client.patch(f'/api/orders/{order_id}/status', headers=owner,
                             json={'status': 'CANCELLED'})
    assert cancelled.status_code == 200 and cancelled.json['status'] == 'CANCELLED'
    assert client.patch(f'/api/orders/{order_id}/status', headers=owner,
                        json={'status': 'CANCELLED'}).status_code == 409
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == Decimal('5.00')


def test_admin_product_management_paginates_and_searches(client, app):
    admin = login(client)
    with app.app_context():
        db.session.add_all([
            Product(name='Milk A', price_per_unit=Decimal('40'), unit='litre', category='Milk', stock_qty=2),
            Product(name='Milk B', price_per_unit=Decimal('45'), unit='litre', category='Milk', stock_qty=2),
        ])
        db.session.commit()
    first = client.get('/api/products/manage?page=1&per_page=1', headers=admin)
    assert first.status_code == 200 and first.json['total'] == 2 and first.json['pages'] == 2
    search = client.get('/api/products/manage?q=Milk%20B', headers=admin)
    assert search.json['total'] == 1 and search.json['items'][0]['name'] == 'Milk B'


def test_customer_subscription_listing_is_paginated_with_real_counts(client, app):
    customer_headers = login(client, 'asha@test.com', 'Asha@1234')
    with app.app_context():
        product = Product(name='Daily Milk', price_per_unit=Decimal('50'), unit='litre',
                          category='Milk', stock_qty=10)
        db.session.add(product)
        db.session.commit()
        product_id = product.product_id
    created = client.post('/api/subscriptions/', headers=customer_headers, json={
        'product_id': product_id, 'quantity': 1, 'plan_type': 'DAILY',
    })
    assert created.status_code == 201
    listing = client.get('/api/subscriptions/mine?page=1&per_page=1', headers=customer_headers)
    assert listing.status_code == 200
    assert listing.json['total'] == 1 and listing.json['pages'] == 1
    assert listing.json['status_counts']['ACTIVE'] == 1
    assert listing.json['items'][0]['sub_id'] == created.json['sub_id']


def test_product_order_delivery_is_linked_across_all_three_roles(client, app):
    from services.delivery import business_today
    from routes.auth import hash_password
    admin_headers = login(client)
    customer_headers = login(client, 'asha@test.com', 'Asha@1234')
    with app.app_context():
        customer = User.query.filter_by(email='asha@test.com').one()
        driver = User(name='Route Executive', email='route@test.com',
                      password_hash=hash_password('RouteDriver123'), role='DELIVERY',
                      phone='111', address='Depot', area=customer.area)
        db.session.add(driver)
        db.session.flush()
        executive = DeliveryExec(user_id=driver.user_id, assigned_area=customer.area)
        db.session.add(executive)
        db.session.commit()

    product = client.post('/api/products/', headers=admin_headers, json={
        'name': 'Fresh Milk', 'description': 'Daily pasteurised milk',
        'image_url': 'https://images.example.test/milk.jpg', 'category': 'Milk',
        'unit': 'litre', 'price_per_unit': 60, 'stock_qty': 4, 'reorder_level': 1,
    })
    assert product.status_code == 201
    product_id = product.json['product_id']
    catalog = client.get('/api/products/').json['items']
    assert next(row for row in catalog if row['product_id'] == product_id)['image_url'] == 'https://images.example.test/milk.jpg'

    delivery_day = business_today()
    placed = client.post('/api/orders/', headers={**customer_headers, 'Idempotency-Key': 'three-role-order'},
                         json={'delivery_date': delivery_day.isoformat(),
                               'items': [{'product_id': product_id, 'quantity': 1}]})
    assert placed.status_code == 201
    order_id = placed.json['order_id']
    assert placed.json['delivery_date'] == delivery_day.isoformat()
    assert client.get('/api/orders/', headers=admin_headers).json['items'][0]['customer_name'] == 'Asha'
    route_rows = client.get(f'/api/deliveries/schedule?date={delivery_day.isoformat()}',
                            headers=admin_headers).json
    stop = next(row for row in route_rows if row['order_id'] == order_id)
    assert stop['exec_id'] is not None and stop['customer'] == 'Asha'

    driver_headers = login(client, 'route@test.com', 'RouteDriver123')
    assert any(row['order_id'] == order_id for row in client.get('/api/deliveries/today', headers=driver_headers).json)
    customer_delivery = next(row for row in client.get('/api/deliveries/mine', headers=customer_headers).json
                             if row['order_id'] == order_id)
    assert customer_delivery['status'] == 'PENDING'
    assert client.get(f"/api/deliveries/{customer_delivery['delivery_id']}/qr.png",
                      headers=customer_headers).mimetype == 'image/png'
    with app.app_context():
        delivery = db.session.get(Delivery, customer_delivery['delivery_id'])
        delivery_id, qr_hash = delivery.delivery_id, delivery.qr_hash
        reserved_stock = db.session.get(Product, product_id).stock_qty
    assert client.post('/api/deliveries/verify', headers=driver_headers,
                       json={'delivery_id': delivery_id, 'hash': qr_hash}).status_code == 200
    assert client.post('/api/deliveries/verify', headers=driver_headers,
                       json={'delivery_id': delivery_id, 'hash': qr_hash}).status_code == 409
    assert client.get('/api/orders/', headers=admin_headers).json['items'][0]['status'] == 'FULFILLED'
    assert next(row for row in client.get('/api/deliveries/mine', headers=customer_headers).json
                if row['delivery_id'] == delivery_id)['status'] == 'DELIVERED'
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == reserved_stock
        assert StockMovement.query.filter_by(product_id=product_id, movement_type='ORDER').count() == 1
        assert Notification.query.filter_by(subject='New customer order').count() == 1


def test_admin_retry_reissues_qr_for_failed_delivery(client, app):
    from services.delivery import business_today, qr_expiry
    from routes.auth import hash_password
    with app.app_context():
        customer = User.query.filter_by(email='asha@test.com').one()
        driver = User(name='Retry Executive', email='retry@test.com',
                      password_hash=hash_password('RetryDriver123'), role='DELIVERY',
                      phone='112', address='Depot', area=customer.area)
        product = Product(name='Curd', price_per_unit=Decimal('40'), unit='kg',
                          category='Dairy', stock_qty=Decimal('3'), reorder_level=Decimal('1'))
        db.session.add_all([driver, product])
        db.session.flush()
        executive = DeliveryExec(user_id=driver.user_id, assigned_area=customer.area)
        subscription = Subscription(user_id=customer.user_id, product_id=product.product_id,
                                    quantity=Decimal('1'), unit_price=Decimal('40'),
                                    plan_type='DAILY', status='ACTIVE', start_date=business_today())
        db.session.add_all([executive, subscription])
        db.session.flush()
        delivery = Delivery(sub_id=subscription.sub_id, exec_id=executive.exec_id,
                            scheduled_date=business_today(), status='FAILED',
                            exception_reason='Customer unavailable', qr_hash=None)
        db.session.add(delivery)
        db.session.commit()
        delivery_id = delivery.delivery_id
    response = client.post(f'/api/deliveries/{delivery_id}/retry', headers=login(client), json={})
    assert response.status_code == 200
    assert response.json['status'] == 'PENDING'
    assert response.json['scheduled_date'] == (business_today() + timedelta(days=1)).isoformat()
    with app.app_context():
        retried = db.session.get(Delivery, delivery_id)
        assert retried.qr_hash and retried.qr_nonce and retried.exception_reason is None
        assert retried.qr_expires_at == qr_expiry(retried.scheduled_date)


def test_monthly_subscription_clamps_to_short_month_end():
    from services.delivery import is_due
    sub = SimpleNamespace(status='ACTIVE', start_date=date(2026, 1, 31), end_date=None,
                          plan_type='MONTHLY')
    assert is_due(sub, date(2026, 2, 28))
    assert is_due(sub, date(2026, 4, 30))
    assert not is_due(sub, date(2026, 4, 29))


def test_staff_lifecycle_and_customer_access_control(client):
    admin = login(client)
    created = client.post('/api/auth/staff', headers=admin, json={
        'name': 'Driver One', 'email': 'driver1@test.com', 'password': 'Driver1234',
        'phone': '111', 'address': 'Home', 'area': 'North', 'assigned_area': 'North',
    })
    assert created.status_code == 201
    assert len(client.get('/api/auth/staff', headers=admin).json) == 1
    assert client.get('/api/auth/staff', headers=login(client, 'asha@test.com', 'Asha@1234')).status_code == 403
    disabled = client.patch(f"/api/auth/staff/{created.json['user_id']}", headers=admin,
                            json={'is_active': False})
    assert disabled.status_code == 200


def test_supplier_purchase_receives_stock_once(client, app):
    with app.app_context():
        supplier = Supplier(name='Farm', phone='111')
        product = Product(name='Curd', price_per_unit=Decimal('40'), unit='kg', category='Dairy',
                          stock_qty=Decimal('1'), reorder_level=Decimal('1'))
        db.session.add_all([supplier, product])
        db.session.commit()
        supplier_id, product_id = supplier.supplier_id, product.product_id
    headers = {**login(client), 'Idempotency-Key': 'purchase-once'}
    payload = {'items': [{'product_id': product_id, 'quantity': 3, 'unit_cost': 22}]}
    assert client.post(f'/api/suppliers/{supplier_id}/purchases', headers=headers, json=payload).status_code == 201
    assert client.post(f'/api/suppliers/{supplier_id}/purchases', headers=headers, json=payload).status_code == 200
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == Decimal('4.00')


def test_inventory_restock_idempotency_prevents_double_stock(client, app):
    with app.app_context():
        product = Product(name='Ghee', price_per_unit=Decimal('500'), unit='litre', category='Dairy',
                          stock_qty=Decimal('2'), reorder_level=Decimal('1'))
        db.session.add(product)
        db.session.commit()
        product_id = product.product_id
    headers = {**login(client), 'Idempotency-Key': 'restock-once'}
    path = f'/api/inventory/{product_id}/restock'
    assert client.post(path, headers=headers, json={'quantity': 3}).status_code == 200
    replay = client.post(path, headers=headers, json={'quantity': 3})
    assert replay.status_code == 200 and replay.json['idempotent_replay'] is True
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == Decimal('5.00')


def test_notification_reads_are_user_scoped(client, app):
    with app.app_context():
        admin = User.query.filter_by(role='ADMIN').first()
        row = Notification(user_id=admin.user_id, channel='IN_APP', subject='Private', message='Secret')
        db.session.add(row)
        db.session.commit()
        notification_id = row.notif_id
    customer = login(client, 'asha@test.com', 'Asha@1234')
    assert client.patch(f'/api/notifications/{notification_id}/read', headers=customer).status_code == 404


def test_exports_include_csv_and_staff_endpoint(client):
    headers = login(client)
    report = client.get('/api/reports/customers?format=csv', headers=headers)
    assert report.status_code == 200
    assert report.mimetype == 'text/csv'
    assert b'Customer ID' in report.data
    assert client.get('/api/reports/billing?format=json', headers=headers).status_code == 400

