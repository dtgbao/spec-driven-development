from fastapi.testclient import TestClient

from app.main import app


def test_price_in_cents():
    with TestClient(app) as client:
        r = client.get("/items/A1")
    assert r.json() == {"code": "A1", "price_cents": 1999}


def test_unknown_item():
    with TestClient(app) as client:
        assert client.get("/items/ZZ").status_code == 404
