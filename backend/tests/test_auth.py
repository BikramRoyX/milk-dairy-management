from conftest import login

def test_TC001_registration_valid(client):
    r=client.post('/api/auth/register',json={'name':'New','email':'new@test.com','password':'Password1','phone':'1','address':'Road','area':'North'});assert r.status_code==201

def test_TC002_login_wrong_password(client):
    r=client.post('/api/auth/login',json={'email':'asha@test.com','password':'wrong'});assert r.status_code==401 and r.json['error']=='Invalid credentials'

def test_TC003_customer_forbidden_admin_route(client):
    assert client.get('/api/analytics/summary',headers=login(client,'asha@test.com','Asha@1234')).status_code==403

def test_TC015_login_unknown_email_same_error(client):
    r=client.post('/api/auth/login',json={'email':'missing@test.com','password':'wrong'});assert r.status_code==401 and r.json['error']=='Invalid credentials'

def test_TC016_duplicate_registration_conflict(client):
    r=client.post('/api/auth/register',json={'name':'A','email':'asha@test.com','password':'Password1','phone':'1','address':'x','area':'North'});assert r.status_code==409
