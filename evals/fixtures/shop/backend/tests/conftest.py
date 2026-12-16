import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://shop:shop@localhost:5432/shop_test"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import SessionLocal, engine
from app.main import app
from app.models import Category, Product

ADA = {
    "full_name": "Ada Lovelace",
    "street": "1 Main St",
    "city": "Springfield",
    "postal_code": "12345",
    "country": "US",
}

TABLES = "order_lines, orders, cart_lines, guest_sessions, products, categories"


@pytest.fixture(scope="session", autouse=True)
def migrated():
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_tables(migrated):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))


@pytest.fixture
def catalog():
    with SessionLocal() as db:
        kitchen = Category(name="Kitchen")
        db.add(kitchen)
        db.flush()
        db.add_all([
            Product(name="Coffee Mug", description="A mug", category_id=kitchen.id, price="12.50", stock=5),
            Product(name="Tea Pot", description="A pot", category_id=kitchen.id, price="22.49", stock=2),
            Product(name="Water Jug", description="A jug", category_id=kitchen.id, price="9.00", stock=0),
        ])
        db.commit()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def ada():
    return dict(ADA)
