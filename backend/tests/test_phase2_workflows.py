from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from conftest import login
from extensions import db
from models import Notification, Product, Supplier, User


def test_logout_revokes_access_token(client):
    headers = login(client, 'asha@test.com', 'Asha@1234')
    assert client.post('/api/auth/logout', headers=headers).status_code == 200
    assert client.get('/api/customers/me', headers=headers).status_code == 401


def test_password_reset_is_one_time_and_invalidates_old_tokens(client, app, monkeypatch):
    prior_token = login(client, 'asha@test.com', 'Asha@1234')
    app.config['SMTP_HOST'] = 'smtp.test.invalid'
    sent = []
    monkeypatch.setattr('routes.auth.send_email', lambda address, subject, message: sent.append(message))
    response = client.post('/api/auth/password-reset/request', json={'email': 'asha@test.com'})
    assert response.status_code == 200 and len(sent) == 1
    token = sent[0].split('one-time token to reset your password: ', 1)[1].splitlines()[0]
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
    with app.app_context():
        assert db.session.get(Product, product_id).stock_qty == Decimal('3.00')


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

