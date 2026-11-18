from conftest import login

def test_TC004_admin_adds_product(client):
    r=client.post('/api/products/',json={'name':'Milk','price_per_unit':56,'unit':'litre','category':'Milk','stock_qty':10,'reorder_level':2},headers=login(client));assert r.status_code==201
    assert client.get('/api/products/').json['items'][0]['name']=='Milk'

def test_product_negative_price_rejected(client):
    r=client.post('/api/products/',json={'name':'Bad','price_per_unit':-1,'unit':'u','category':'c'},headers=login(client));assert r.status_code==400
