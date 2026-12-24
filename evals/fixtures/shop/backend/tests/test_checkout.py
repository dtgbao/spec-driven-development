import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal, engine
from app.main import app
from app.models import Order, Product

MUG, POT = 1, 2


def add(client, product_id, times=1):
    for _ in range(times):
        assert client.post("/cart/lines", json={"product_id": product_id}).status_code == 200


def stock(product_id):
    with SessionLocal() as db:
        return db.get(Product, product_id).stock


def order_count(client):
    with SessionLocal() as db:
        return db.scalar(
            select(func.count()).select_from(Order).where(Order.session_id == client.cookies["session_id"])
        )


def checkout(client, address):
    return client.post("/checkout", json=address)


def test_tc49_checkout_records_order(client, catalog, ada):
    add(client, MUG, 2)
    response = checkout(client, ada)
    assert response.status_code == 201
    body = response.json()
    assert body["total"] == "25.00"
    assert [(l["name"], l["quantity"], l["unit_price"]) for l in body["lines"]] == [("Coffee Mug", 2, "12.50")]


def test_tc50_checkout_lowers_stock(client, catalog, ada):
    add(client, MUG, 2)
    checkout(client, ada)
    assert stock(MUG) == 3


def test_tc51_checkout_empties_cart(client, catalog, ada):
    add(client, MUG, 2)
    checkout(client, ada)
    assert client.get("/cart").json() == {"lines": []}


def test_tc52_blank_city_is_422_naming_city(client, catalog, ada):
    add(client, MUG)
    response = checkout(client, {**ada, "city": "   "})
    assert response.status_code == 422
    assert "city" in response.json()["detail"][0]["loc"]


def test_tc53_new_session_has_empty_cart(client, catalog, ada):
    response = checkout(client, ada)
    assert response.status_code == 409
    assert response.json() == {"detail": "cart is empty"}


def test_tc63_second_checkout_is_409(client, catalog, ada):
    add(client, MUG)
    checkout(client, ada)
    response = checkout(client, ada)
    assert response.status_code == 409
    assert response.json() == {"detail": "cart is empty"}


def test_tc64_double_checkout_records_one_order(client, catalog, ada):
    add(client, MUG)
    checkout(client, ada)
    checkout(client, ada)
    assert order_count(client) == 1


@pytest.fixture
def short_stock(client, catalog, ada):
    add(client, MUG)
    add(client, POT, 2)
    with TestClient(app) as b:
        add(b, POT)
        assert checkout(b, ada).status_code == 201
    return checkout(client, ada)


def test_tc65_short_stock_is_409(short_stock):
    assert short_stock.status_code == 409
    assert short_stock.json() == {"detail": "not enough stock: Tea Pot"}


def test_tc66_short_stock_keeps_other_stock(short_stock):
    assert stock(MUG) == 5


def test_tc67_short_stock_keeps_cart(short_stock, client):
    lines = client.get("/cart").json()["lines"]
    assert [(l["product_id"], l["quantity"]) for l in lines] == [(MUG, 1), (POT, 2)]


def test_tc68_short_stock_records_no_order(short_stock, client):
    assert order_count(client) == 0


def test_tc69_tc70_two_threads_one_wins(catalog, ada):
    clients = [TestClient(app), TestClient(app)]
    for c in clients:
        add(c, POT, 2)
    barrier = threading.Barrier(2)
    codes = []

    def run(c):
        barrier.wait()
        codes.append(checkout(c, ada).status_code)

    threads = [threading.Thread(target=run, args=(c,)) for c in clients]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [201, 409]
    assert stock(POT) == 0


def test_tc73_buying_all_stock_is_201(client, catalog, ada):
    add(client, POT, 2)
    assert checkout(client, ada).status_code == 201
    assert stock(POT) == 0


def test_tc74_negative_stock_is_refused_by_database(catalog):
    with engine.begin() as conn:
        with pytest.raises(IntegrityError):
            conn.execute(text("UPDATE products SET stock = -1 WHERE id = 1"))
