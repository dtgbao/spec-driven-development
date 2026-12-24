from fastapi.testclient import TestClient

from app.main import app

MUG, POT, JUG = 1, 2, 3


def add(client, product_id):
    return client.post("/cart/lines", json={"product_id": product_id})


def test_tc34_add_to_empty_cart(client, catalog):
    response = add(client, MUG)
    assert response.status_code == 200
    lines = response.json()["lines"]
    assert [(l["name"], l["quantity"]) for l in lines] == [("Coffee Mug", 1)]


def test_tc35_add_twice_raises_quantity(client, catalog):
    add(client, MUG)
    assert add(client, MUG).json()["lines"][0]["quantity"] == 2


def test_tc36_unknown_product_is_404(client, catalog):
    response = add(client, 9999)
    assert response.status_code == 404
    assert response.json() == {"detail": "product not found: 9999"}


def test_tc37_no_stock_is_409(client, catalog):
    response = add(client, JUG)
    assert response.status_code == 409
    assert response.json() == {"detail": "not enough stock: Water Jug"}


def test_tc38_no_stock_leaves_cart_empty(client, catalog):
    add(client, JUG)
    assert client.get("/cart").json() == {"lines": []}


def test_tc45_third_add_is_409(client, catalog):
    add(client, POT)
    add(client, POT)
    response = add(client, POT)
    assert response.status_code == 409
    assert response.json() == {"detail": "not enough stock: Tea Pot"}


def test_tc46_third_add_keeps_quantity(client, catalog):
    for _ in range(3):
        add(client, POT)
    assert client.get("/cart").json()["lines"][0]["quantity"] == 2


def test_tc59_session_reads_its_own_cart(client, catalog):
    add(client, MUG)
    lines = client.get("/cart").json()["lines"]
    assert [(l["name"], l["quantity"]) for l in lines] == [("Coffee Mug", 1)]


def test_tc60_other_session_sees_no_line(client, catalog):
    add(client, MUG)
    with TestClient(app) as other:
        assert other.get("/cart").json() == {"lines": []}
