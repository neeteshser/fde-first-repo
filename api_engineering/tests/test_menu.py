def test_list_menu_is_seeded(client):
    r = client.get("/menu/")
    assert r.status_code == 200
    assert [i["name"] for i in r.json()] == ["Pizza", "Burger", "Salad"]


def test_list_menu_pagination(client):
    assert len(client.get("/menu/?limit=2").json()) == 2
    assert [i["name"] for i in client.get("/menu/?skip=2").json()] == ["Salad"]


def test_get_menu_item(client):
    r = client.get("/menu/1")
    assert r.status_code == 200
    assert r.json()["name"] == "Pizza"


def test_get_missing_item_returns_404(client):
    r = client.get("/menu/999")
    assert r.status_code == 404
    assert "999" in r.json()["detail"]


def test_create_menu_item(client):
    r = client.post("/menu/", json={"name": "Pasta", "price": 9.5})
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 4
    assert body["available"] is True
    assert client.get(f"/menu/{body['id']}").json()["name"] == "Pasta"


def test_create_rejects_invalid_price(client):
    assert client.post("/menu/", json={"name": "Free", "price": 0}).status_code == 422
    assert client.post("/menu/", json={"name": "", "price": 1}).status_code == 422
    assert client.post("/menu/", json={"price": 1}).status_code == 422


def test_update_changes_only_sent_fields(client):
    r = client.put("/menu/1", json={"price": 10.5})
    assert r.status_code == 200
    assert r.json()["price"] == 10.5
    assert r.json()["name"] == "Pizza"
    assert client.get("/menu/1").json()["price"] == 10.5


def test_update_rejects_negative_price(client):
    assert client.put("/menu/1", json={"price": -1}).status_code == 422


def test_update_missing_item_returns_404(client):
    assert client.put("/menu/999", json={"price": 1}).status_code == 404


def test_delete_menu_item(client):
    r = client.delete("/menu/3")
    assert r.status_code == 204
    assert r.content == b""
    assert client.get("/menu/3").status_code == 404


def test_delete_missing_item_returns_404(client):
    assert client.delete("/menu/999").status_code == 404


def test_data_persists_across_requests(client):
    client.post("/menu/", json={"name": "Soup", "price": 4})
    names = [i["name"] for i in client.get("/menu/").json()]
    assert "Soup" in names and len(names) == 4
