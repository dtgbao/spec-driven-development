def test_tc30_new_session_cookie_is_http_only(client):
    response = client.get("/cart")
    assert response.status_code == 200
    header = response.headers["set-cookie"]
    assert header.startswith("session_id=")
    assert "httponly" in header.lower()


def test_tc31_session_id_has_256_bits(client):
    client.get("/cart")
    assert len(client.cookies["session_id"]) == 43


def test_tc32_unknown_cookie_gets_a_new_one(client):
    response = client.get("/cart", cookies={"session_id": "unknown"})
    header = response.headers["set-cookie"]
    assert header.startswith("session_id=")
    assert not header.startswith("session_id=unknown")


def test_tc33_unknown_cookie_gets_an_empty_cart(client):
    response = client.get("/cart", cookies={"session_id": "unknown"})
    assert response.json() == {"lines": []}
