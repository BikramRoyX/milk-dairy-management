from datetime import date
from conftest import login
from extensions import db
from models import User,Product,Delivery,Subscription

def test_analytics_and_reports_admin_access(client):
    headers=login(client);assert client.get('/api/analytics/summary',headers=headers).status_code==200
    assert client.get('/api/reports/inventory',headers=headers).status_code==200
    assert client.get('/api/reports/complaints',headers=headers).status_code==200
    assert client.get('/api/reports/delivery-schedule',headers=headers).status_code==200
