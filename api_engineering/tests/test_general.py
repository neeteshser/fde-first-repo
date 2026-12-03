def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json() == {"message": "Welcome to My API!"}


def test_items_latest_is_not_shadowed_by_item_id(client):
    r = client.get("/items/latest")
    assert r.status_code == 200
    assert r.json() == {"message": "This is the latest item."}


def test_read_item_with_optional_query(client):
    assert client.get("/items/5").json() == {"item_id": 5, "q": None}
    assert client.get("/items/5?q=abc").json() == {"item_id": 5, "q": "abc"}
    assert client.get("/items/notanint").status_code == 422


def test_item_names_enum(client):
    r = client.get("/item-names/item2")
    assert r.status_code == 200
    assert r.json()["message"] == "You selected item2."
    assert client.get("/item-names/bogus").status_code == 422


def test_path_parameter_accepts_slashes(client):
    r = client.get("/recipes/a/b/c.txt")
    assert r.status_code == 200
    assert r.json()["file_path"] == "a/b/c.txt"


def test_search_defaults_and_overrides(client):
    assert client.get("/search/").json() == {"item": "item1", "skip": 0, "limit": 10}
    assert client.get("/search/?skip=3&limit=5").json()["limit"] == 5


def test_docs_lists_every_router(client):
    paths = set(client.get("/openapi.json").json()["paths"])
    for expected in ("/", "/menu/", "/menu/{item_id}", "/orders/", "/customers/", "/token"):
        assert expected in paths
