def test_tc47_removed_line_is_gone(client, catalog):
    client.post("/cart/lines", json={"product_id": 1})
    response = client.delete("/cart/lines/1")
    assert response.status_code == 200
    assert response.json() == {"lines": []}
    assert client.get("/cart").json() == {"lines": []}


def test_tc48_line_not_in_cart_is_404(client, catalog):
    client.post("/cart/lines", json={"product_id": 1})
    response = client.delete("/cart/lines/2")
    assert response.status_code == 404
    assert response.json() == {"detail": "line not in cart: 2"}
