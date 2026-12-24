def names(response):
    return [p["name"] for p in response.json()]


def test_tc23_search_ug_matches_mug_and_jug(client, catalog):
    response = client.get("/products", params={"q": "ug"})
    assert response.status_code == 200
    assert names(response) == ["Coffee Mug", "Water Jug"]


def test_tc24_search_is_case_insensitive(client, catalog):
    assert "Coffee Mug" in names(client.get("/products", params={"q": "MUG"}))


def test_tc25_empty_term_lists_all_products(client, catalog):
    assert len(client.get("/products", params={"q": ""}).json()) == 3


def test_tc26_no_match_gives_empty_list(client, catalog):
    assert client.get("/products", params={"q": "zzz"}).json() == []


def test_tc71_percent_is_plain_text(client, catalog):
    assert client.get("/products", params={"q": "%"}).json() == []
