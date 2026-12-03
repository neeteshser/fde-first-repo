VALID_ORDER = {
    "customer": {"name": "Neetesh", "phone": "+14155552671"},
    "items": [{"name": "Pizza", "quantity": 2}],
}


def test_create_order(client):
    r = client.post("/orders/", json=VALID_ORDER)
    assert r.status_code == 200
    order = r.json()["order"]
    assert order["pickup_time"] == "as soon as possible"
    assert order["notes"] is None


def test_order_validation(client):
    bad_qty = {**VALID_ORDER, "items": [{"name": "Pizza", "quantity": 21}]}
    assert client.post("/orders/", json=bad_qty).status_code == 422
    bad_phone = {**VALID_ORDER, "customer": {"name": "Neetesh", "phone": "abc"}}
    assert client.post("/orders/", json=bad_phone).status_code == 422
    short_name = {**VALID_ORDER, "customer": {"name": "Al", "phone": "+14155552671"}}
    assert client.post("/orders/", json=short_name).status_code == 422


def test_create_customer_hides_password(client):
    r = client.post(
        "/customers/",
        json={"name": "neetesh", "email": "a@b.c", "password": "12345678"},
    )
    assert r.status_code == 201
    assert r.json() == {"id": 7, "name": "neetesh", "email": "a@b.c"}


def test_create_customer_rejects_short_password(client):
    r = client.post("/customers/", json={"name": "n", "email": "a@b.c", "password": "short"})
    assert r.status_code == 422
