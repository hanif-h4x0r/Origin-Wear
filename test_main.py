from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app, get_db, Base, Product, User
import os, bcrypt
from dotenv import load_dotenv
load_dotenv

TEST_DATABASE_URL = f"postgresql+psycopg2://{os.getenv("DB_USER")}:{os.getenv("DB_PASSWORD")}@{os.getenv("DB_HOST")}:{os.getenv("DB_PORT")}/origin_wear_test"
test_engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(bind=test_engine)
Base.metadata.create_all(bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

db = TestingSessionLocal()
if db.query(Product).first() is None:
    db.add(Product(name="T-Shirt", price=155000))
    db.commit()
if db.query(User).filter(User.email == "hoki@gmail.com").first() is None:
    hashed = bcrypt.hashpw(b"hoki123", bcrypt.gensalt()).decode()
    db.add(User(email="hoki@gmail.com", password_hash=hashed))
    db.commit()
db.close

def test_get_products():
    response = client.get("/api/products")
    assert response.status_code == 200

def test_get_product_by_id():
    response = client.get("/api/products/1")
    assert response.status_code == 200
    assert response.json()["name"] == "T-Shirt"
    assert response.json()["price"] == 155000

def test_post_product_without_token():
    response = client.post("/api/products", json={"name": "jancok", "price": 120})
    assert response.status_code == 401

def test_register_duplicate_email():
    response = client.post("/api/register", json={"email": "hoki@gmail.com", "password": "hoki123"})
    assert response.status_code == 400

    