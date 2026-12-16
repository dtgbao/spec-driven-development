from decimal import Decimal

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Category, Product
from app.seed import seed


def counts(db):
    return (
        db.scalar(select(func.count()).select_from(Product)),
        db.scalar(select(func.count()).select_from(Category)),
    )


def test_tc54_seed_gives_20_products_in_4_categories():
    with SessionLocal() as db:
        seed(db)
        assert counts(db) == (20, 4)


def test_tc55_each_product_is_complete():
    with SessionLocal() as db:
        seed(db)
        for p in db.scalars(select(Product)):
            assert p.name and p.description
            assert p.price > Decimal("0.00")
            assert p.stock >= 0


def test_tc56_seed_twice_keeps_counts():
    with SessionLocal() as db:
        seed(db)
        seed(db)
        assert counts(db) == (20, 4)


def test_tc58_list_returns_all_20_in_one_response(client):
    with SessionLocal() as db:
        seed(db)
    assert len(client.get("/products").json()) == 20
