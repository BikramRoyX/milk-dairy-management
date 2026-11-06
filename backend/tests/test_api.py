import pytest
from extensions import db
from models import Product
from tests.conftest import create_test_app

@pytest.fixture

def client():
    app = create_test_app()
    with app.app_context():
        db.create_all()
        db.session.add(Product(name="Whole Milk", price=2.50, stock_quantity=20, low_stock_threshold=5))
        db.session.commit()
        with app.test_client() as client:
            yield client
        db.session.remove()
        db.drop_all()


def test_health(client):
    assert client.get("/api/health").status_code == 200


def test_customer_registration_and_login(client):
    response = client.post("/api/auth/register", json={"full_name": "Test Customer", "email": "customer@example.test", "password": "valid-demo-password"})
    assert response.status_code == 201
    login = client.post("/api/auth/login", json={"email": "customer@example.test", "password": "valid-demo-password"})
    assert login.status_code == 200
    assert login.json["user"]["role"] == "customer"


def test_product_catalogue_is_public(client):
    response = client.get("/api/products")
    assert response.status_code == 200
    assert response.json[0]["name"] == "Whole Milk"
