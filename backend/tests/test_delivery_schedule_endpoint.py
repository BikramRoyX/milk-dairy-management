from conftest import login


def test_admin_can_generate_delivery_schedule(client):
    headers = login(client)
    response = client.post('/api/deliveries/generate', json={}, headers=headers)
    assert response.status_code == 200
    assert response.json['created'] == 0
    repeated = client.post('/api/deliveries/generate', json={}, headers=headers)
    assert repeated.status_code == 200
    assert repeated.json['created'] == 0


def test_customer_cannot_generate_delivery_schedule(client):
    response = client.post('/api/deliveries/generate', json={}, headers=login(
        client, 'asha@test.com', 'Asha@1234'))
    assert response.status_code == 403


def test_generation_rejects_invalid_or_out_of_range_dates(client):
    headers = login(client)
    invalid = client.post('/api/deliveries/generate', json={'date': 'not-a-date'}, headers=headers)
    assert invalid.status_code == 400
    ancient = client.post('/api/deliveries/generate', json={'date': '2000-01-01'}, headers=headers)
    assert ancient.status_code == 400
