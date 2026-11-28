from extensions import db
from models import CustomerAddress, DeliveryExec, Product, User
from sqlalchemy import text


def test_health(client):
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.json == {'status': 'ok'}


def test_health_response_includes_configured_cors_origin(client):
    response = client.options(
        '/api/auth/register',
        headers={
            'Origin': 'http://localhost:5173',
            'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'content-type',
        },
    )
    assert response.status_code == 200
    assert response.headers['Access-Control-Allow-Origin'] == 'http://localhost:5173'


def test_readiness_passes_with_application_schema(client):
    response = client.get('/api/health/ready')
    assert response.status_code == 200
    assert response.json == {
        'status': 'ok',
        'checks': {'database': 'ok', 'schema': 'ok'},
    }


def test_readiness_requires_application_schema(client, app):
    with app.app_context():
        db.drop_all()

    response = client.get('/api/health/ready')
    assert response.status_code == 503
    assert response.json == {
        'status': 'unavailable',
        'checks': {'database': 'ok', 'schema': 'unavailable'},
    }


def test_readiness_requires_columns_used_by_application(client, app):
    with app.app_context():
        db.session.execute(text('ALTER TABLE products DROP COLUMN image_url'))
        db.session.commit()

    response = client.get('/api/health/ready')
    assert response.status_code == 503
    assert response.json == {
        'status': 'unavailable',
        'checks': {'database': 'ok', 'schema': 'unavailable'},
    }


def test_customer_registration_and_login(client):
    response = client.post('/api/auth/register', json={
        'name': 'Test Customer',
        'email': 'customer@example.test',
        'password': 'valid-demo-password',
        'phone': '111',
        'address': '1 Test Road',
        'area': 'North',
    })
    assert response.status_code == 201
    login = client.post('/api/auth/login', json={
        'email': 'customer@example.test',
        'password': 'valid-demo-password',
    })
    assert login.status_code == 200
    assert login.json['role'] == 'CUSTOMER'
    assert login.json.get('access_token')


def test_public_registration_cannot_create_delivery_accounts(client, app):
    response = client.post('/api/auth/register', json={
        'name': 'New Executive', 'email': 'driver@example.test',
        'password': 'valid-demo-password', 'phone': '222',
        'address': '2 Route Road', 'area': 'North', 'role': 'DELIVERY',
    })
    assert response.status_code == 400
    with app.app_context():
        assert User.query.filter_by(email='driver@example.test').first() is None
        assert DeliveryExec.query.count() == 0


def test_admin_registration_requires_key_and_creates_login_account(client, app):
    payload = {
        'name': 'New Admin', 'email': 'new-admin@example.test',
        'password': 'valid-demo-password', 'phone': '333',
        'address': 'Dairy Office', 'area': 'North', 'business_name': 'Northside Dairy',
        'role': 'ADMIN',
    }
    assert client.post('/api/auth/register', json=payload).status_code == 503
    app.config['ADMIN_REGISTRATION_KEY'] = 'replace-with-a-unique-secret-key-of-at-least-32-characters'
    assert client.post('/api/auth/register', json=payload).status_code == 503
    app.config['ADMIN_REGISTRATION_KEY'] = app.config['JWT_SECRET_KEY']
    assert client.post('/api/auth/register', json=payload).status_code == 503
    app.config['ADMIN_REGISTRATION_KEY'] = 'a' * 40
    assert client.post('/api/auth/register', json={
        **payload, 'admin_registration_key': 'incorrect-key',
    }).status_code == 403
    registered = client.post('/api/auth/register', json={
        **payload, 'admin_registration_key': 'a' * 40,
    })
    assert registered.status_code == 201
    assert registered.json['role'] == 'ADMIN'
    assert registered.json['message'] == 'Administrator account created. Sign in to open the admin workspace.'
    signed_in = client.post('/api/auth/login', json={
        'email': payload['email'], 'password': payload['password'], 'portal': 'ADMIN',
    })
    assert signed_in.status_code == 200
    assert signed_in.json['user']['role'] == 'ADMIN'
    assert signed_in.json['user']['business_name'] == 'Northside Dairy'
    assert signed_in.json['user']['area'] == 'North'
    with app.app_context():
        account = User.query.filter_by(email=payload['email']).one()
        assert account.role == 'ADMIN'
        assert account.business_name == 'Northside Dairy'
        assert CustomerAddress.query.filter_by(user_id=account.user_id).count() == 0


def test_admin_registration_requires_business_name(client, app):
    app.config['ADMIN_REGISTRATION_KEY'] = 'a' * 40
    payload = {
        'name': 'New Admin', 'email': 'new-admin@example.test',
        'password': 'valid-demo-password', 'phone': '333',
        'address': 'Dairy Office', 'area': 'North', 'role': 'ADMIN',
        'admin_registration_key': 'a' * 40,
    }
    assert client.post('/api/auth/register', json=payload).status_code == 400
    assert client.post('/api/auth/register', json={
        **payload, 'business_name': 'B' * 121,
    }).status_code == 400
    with app.app_context():
        assert User.query.filter_by(email=payload['email']).first() is None


def test_public_registration_is_rate_limited(client, app):
    app.config['REGISTER_MAX_ATTEMPTS'] = 5
    for index in range(5):
        response = client.post('/api/auth/register', json={
            'name': f'Test Customer {index}',
            'email': f'customer{index}@example.test',
            'password': 'valid-demo-password',
            'phone': '111',
            'address': '1 Test Road',
            'area': 'North',
        })
        assert response.status_code == 201
    limited = client.post('/api/auth/register', json={
        'name': 'Too Many',
        'email': 'too-many@example.test',
        'password': 'valid-demo-password',
        'phone': '111',
        'address': '1 Test Road',
        'area': 'North',
    })
    assert limited.status_code == 429
    assert int(limited.headers['Retry-After']) > 0


def test_product_catalogue_is_public(client, app):
    with app.app_context():
        db.session.add(Product(
            name='Whole Milk', price_per_unit=2.50, unit='litre', category='Milk',
            stock_qty=20, reorder_level=5,
        ))
        db.session.commit()
    response = client.get('/api/products/')
    assert response.status_code == 200
    product = response.json['items'][0]
    assert product['name'] == 'Whole Milk'
    assert product['available'] is True
    assert 'stock_qty' not in product
    assert 'reorder_level' not in product
