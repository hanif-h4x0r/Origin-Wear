from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_get_products():
    response = client.get("/api/products")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_product_not_found():
    response = client.get("/app/products")
    assert response.status_code == 404

def test_create_product_without_token():
    response = client.post("api/products", json={"name": "Test", "price": 10000})
    assert response.status_code == 401

def test_product_by_id():
    response = client.get("api/products/1")
    assert response.status_code == 200
    assert response.json()["name"] == "T-Shirt"
    assert response.json()["price"] == 155000

def test_duplicate_email():
    response = client.post("/api/register", json={"email": "hoki@gmail.com", "password": "hoki123"})
    assert response.status_code == 400

def test_successful_register_email():
    response = client.post("/api/register", json={"email": "tai123@gmail.com", "password": "hoki123"})
    assert response.status_code == 201