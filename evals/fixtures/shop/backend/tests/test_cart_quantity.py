MUG = 1


def setup_cart(client):
    client.post("/cart/lines", json={"product_id": MUG})


def patch(client, quantity):
    return client.patch(f"/cart/lines/{MUG}", json={"quantity": quantity})


def quantity(client):
    return client.get("/cart").json()["lines"][0]["quantity"]


def test_tc39_set_quantity(client, catalog):
    setup_cart(client)
    response = patch(client, 3)
    assert response.status_code == 200
    assert response.json()["lines"][0]["quantity"] == 3


def test_tc40_zero_is_422(client, catalog):
    setup_cart(client)
    assert patch(client, 0).status_code == 422


def test_tc41_zero_keeps_quantity(client, catalog):
    setup_cart(client)
    patch(client, 0)
    assert quantity(client) == 1


def test_tc42_fraction_is_422(client, catalog):
    setup_cart(client)
    assert patch(client, 2.5).status_code == 422


def test_tc43_above_stock_is_409(client, catalog):
    setup_cart(client)
    response = patch(client, 6)
    assert response.status_code == 409
    assert response.json() == {"detail": "not enough stock: Coffee Mug"}


def test_tc44_above_stock_keeps_quantity(client, catalog):
    setup_cart(client)
    patch(client, 6)
    assert quantity(client) == 1


def test_tc72_stock_itself_is_accepted(client, catalog):
    setup_cart(client)
    assert patch(client, 5).json()["lines"][0]["quantity"] == 5
