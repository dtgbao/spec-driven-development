from fastapi.testclient import TestClient

from app.main import app


def buy(client, product_id, ada):
    client.post("/cart/lines", json={"product_id": product_id})
    assert client.post("/checkout", json=ada).status_code == 201


def test_tc61_other_session_sees_no_orders(client, catalog, ada):
    buy(client, 1, ada)
    with TestClient(app) as other:
        assert other.get("/orders").json() == []


def test_tc62_newest_order_first(client, catalog, ada):
    buy(client, 1, ada)
    buy(client, 2, ada)
    orders = client.get("/orders").json()
    assert [o["lines"][0]["name"] for o in orders] == ["Tea Pot", "Coffee Mug"]
