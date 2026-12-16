def test_tc27_get_product_1(client, catalog):
    response = client.get("/products/1")
    assert response.status_code == 200
    assert response.json() == {
        "id": 1, "name": "Coffee Mug", "description": "A mug",
        "category": "Kitchen", "price": "12.50", "stock": 5,
    }


def test_tc28_unknown_product_is_404(client, catalog):
    response = client.get("/products/9999")
    assert response.status_code == 404
    assert response.json() == {"detail": "product not found: 9999"}


def test_tc29_price_has_two_decimals(client, catalog):
    assert client.get("/products/3").json()["price"] == "9.00"
