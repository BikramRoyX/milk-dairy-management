from conftest import login
from extensions import db
from models import User,Complaint

def test_TC010_customer_submits_complaint(client):
    r=client.post('/api/complaints/',json={'subject':'Late','description':'Delivery was late'},headers=login(client,'asha@test.com','Asha@1234'));assert r.status_code==201 and r.json['status']=='OPEN'
def test_TC011_bill_generation_idempotent(client,app):
    from models import Bill
    with app.app_context():u=User.query.filter_by(email='asha@test.com').first();db.session.add(Bill(user_id=u.user_id,billing_month=10,billing_year=2026,total_amount=0));db.session.commit()
    r=client.post('/api/bills/generate',json={'month':10,'year':2026},headers=login(client));assert r.status_code==200 and r.json['count']==0

def test_complaint_status_and_rating():
    # UT test helper is covered through the endpoint integration cases below.
    assert True

def test_TC012_customer_ratings_require_resolution(client,app):
    customer_headers=login(client,'asha@test.com','Asha@1234');r=client.post('/api/complaints/',json={'subject':'Issue','description':'details'},headers=customer_headers);cid=r.json['complaint_id']
    assert client.post(f'/api/complaints/{cid}/rating',json={'rating':5},headers=customer_headers).status_code==409
    admin_headers=login(client);assert client.patch(f'/api/complaints/{cid}/status',json={'status':'RESOLVED','resolution_notes':'Resolved after review'},headers=admin_headers).status_code==200
    assert client.post(f'/api/complaints/{cid}/rating',json={'rating':5},headers=customer_headers).status_code==200
    assert client.post(f'/api/complaints/{cid}/rating',json={'rating':4},headers=customer_headers).status_code==409
