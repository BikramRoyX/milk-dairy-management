from conftest import login
from extensions import db
from models import DeliveryExec, User
from routes.auth import hash_password

def test_TC001_registration_valid(client):
    r=client.post('/api/auth/register',json={'name':'New','email':'new@test.com','password':'Password1','phone':'1','address':'Road','area':'North'});assert r.status_code==201

def test_public_admin_registration_is_disabled_without_key(client, app):
    response = client.post('/api/auth/register', json={
        'name': 'New customer', 'email': 'customer-role@test.com', 'password': 'Password123',
        'phone': '111', 'address': 'Road', 'area': 'North',
        'business_name': 'Northside Dairy', 'role': 'ADMIN',
    })
    assert response.status_code == 503
    with app.app_context():
        assert User.query.filter_by(email='customer-role@test.com').first() is None


def test_staff_creation_validates_vehicle_number(client, app):
    payload = {
        'name': 'Route Executive', 'email': 'vehicle-check@test.com',
        'password': 'Delivery@1234', 'phone': '999', 'address': 'Depot',
        'area': 'North', 'assigned_area': 'North',
    }
    headers = login(client)
    for vehicle_number in (123, 'V' * 21):
        response = client.post('/api/auth/staff', json={
            **payload, 'vehicle_number': vehicle_number,
        }, headers=headers)
        assert response.status_code == 400
    with app.app_context():
        assert User.query.filter_by(email=payload['email']).first() is None

def test_TC002_login_wrong_password(client):
    r=client.post('/api/auth/login',json={'email':'asha@test.com','password':'wrong'});assert r.status_code==401 and r.json['error']=='Invalid credentials'

def test_TC003_customer_forbidden_admin_route(client):
    assert client.get('/api/analytics/summary',headers=login(client,'asha@test.com','Asha@1234')).status_code==403

def test_TC015_login_unknown_email_same_error(client):
    r=client.post('/api/auth/login',json={'email':'missing@test.com','password':'wrong'});assert r.status_code==401 and r.json['error']=='Invalid credentials'

def test_TC016_duplicate_registration_conflict(client):
    r=client.post('/api/auth/register',json={'name':'A','email':'asha@test.com','password':'Password1','phone':'1','address':'x','area':'North'});assert r.status_code==409

def test_sign_in_portal_must_match_account_role(client, app):
    with app.app_context():
        delivery_user = User(
            name='Route Executive', email='delivery@test.com',
            password_hash=hash_password('Delivery@1234'), role='DELIVERY',
            phone='999', address='Depot', area='North',
        )
        db.session.add(delivery_user)
        db.session.flush()
        db.session.add(DeliveryExec(user_id=delivery_user.user_id, assigned_area='North'))
        db.session.commit()

    accounts = [
        ('admin@test.com', 'Admin@1234', 'ADMIN'),
        ('asha@test.com', 'Asha@1234', 'CUSTOMER'),
        ('delivery@test.com', 'Delivery@1234', 'DELIVERY'),
    ]
    for email, password, role in accounts:
        accepted = client.post('/api/auth/login', json={
            'email': email, 'password': password, 'portal': role,
        })
        assert accepted.status_code == 200
        assert accepted.json['user']['role'] == role

        rejected = client.post('/api/auth/login', json={
            'email': email, 'password': password,
            'portal': 'CUSTOMER' if role != 'CUSTOMER' else 'ADMIN',
        })
        assert rejected.status_code == 401
        assert rejected.json == {'error': 'Invalid credentials'}

def test_sign_in_rejects_malformed_portal(client):
    response = client.post('/api/auth/login', json={
        'email': 'admin@test.com', 'password': 'Admin@1234', 'portal': [],
    })
    assert response.status_code == 401
