import os
import jwt
import psycopg2
import bcrypt
import time 
import asyncio
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from pathlib import Path
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

BASE = Path(__file__).parent

DATABASE_URL = f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    price = Column(Integer)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

security = HTTPBearer()

app = FastAPI(title="Origin Wear Shop")

templates = Jinja2Templates(directory=BASE / "templates")

def get_conn():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
    )

@app.get("/api/block-loop")
async def block_loop():
    time.sleep(3)
    return {"mode": "async def + time.sleep (WRONG)", "seconds": 3}

@app.get("/api/good-async")
async def good_async():
    await asyncio.sleep(3)
    return {"mode": "async def + await asyncio.sleep (RIGHT)", "seconds": 3}

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired, login again")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user_id


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html")

@app.get("/products")
def products_page(request: Request):
    return templates.TemplateResponse(request, "products.html")

@app.get("/api/products")
def products(db: Session = Depends(get_db)):
    items = db.query(Product).all()
    return [{"id": p.id, "name": p.name, "price": p.price} for p in items]

class ProductCreate(BaseModel):
    name: str
    price: int

@app.post("/api/products", status_code=201)
def create_product(product: ProductCreate, db: Session = Depends(get_db), user_id: int = Depends(get_current_user)):
    new_product = Product(name=product.name, price=product.price)
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return {"id": new_product.id, "name": new_product.name, "price": new_product.price}

@app.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"id": item.id, "name": item.name, "price": item.price}
    

@app.delete("/api/products/{product_id}")
def delete_products(product_id: int, db: Session = Depends(get_db), user_id: int = Depends(get_current_user)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(item)
    db.commit()
    return {"message": "Product deleted"}

@app.put("/api/products/{product_id}")
def update_product(product_id: int, product: ProductCreate, db: Session = Depends(get_db), user_id: int = Depends(get_current_user)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Product not found")
    item.name = product.name
    item.price = product.price
    db.commit()
    db.refresh(item)
    return {"id": item.id, "name": item.name, "price": item.price}
    
class UserCreate(BaseModel):
    email: str
    password: str

@app.post("/api/register", status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user.email).first()
    if existing is not None:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    new_user = User(email=user.email, password_hash=hashed)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"id": new_user.id, "email": new_user.email}

class UserLogin(BaseModel):
    email: str
    password: str

@app.post("/api/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user is None or not bcrypt.checkpw(user.password.encode(), db_user.password_hash.encode()):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = jwt.encode({"sub": str(db_user.id), "exp": datetime.now(timezone.utc) + timedelta(hours=24)}, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}
    



