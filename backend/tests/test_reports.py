from datetime import date
from conftest import login
from extensions import db
from models import User,Product,Delivery,Subscription

def test_analytics_and_reports_admin_access(client):
    headers=login(client);assert client.get('/api/analytics/summary',headers=headers).status_code==200
    assert client.get('/api/reports/inventory',headers=headers).status_code==200
    assert client.get('/api/reports/complaints',headers=headers).status_code==200
    assert client.get('/api/reports/delivery-schedule',headers=headers).status_code==200

def test_advanced_reports_are_database_backed_and_role_protected(client):
    headers=login(client)
    for path in ('monthly-revenue','pending-payments','inventory-movements',
                 'delivery-performance','customer-growth'):
        response=client.get(f'/api/reports/{path}?format=csv',headers=headers)
        assert response.status_code==200
        assert response.mimetype=='text/csv'
    assert client.get('/api/reports/sales?date=not-a-date&format=csv',headers=headers).status_code==400
    customer=login(client,'asha@test.com','Asha@1234')
    assert client.get('/api/reports/pending-payments?format=csv',headers=customer).status_code==403
