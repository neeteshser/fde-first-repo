PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "content-type",
}


def test_allowed_origin_gets_cors_headers(client):
    origin = "http://localhost:5173"
    pre = client.options("/menu/", headers={"Origin": origin, **PREFLIGHT})
    assert pre.status_code == 200
    assert pre.headers["access-control-allow-origin"] == origin
    get = client.get("/menu/", headers={"Origin": origin})
    assert get.headers["access-control-allow-origin"] == origin


def test_unknown_origin_is_not_allowed(client):
    origin = "http://evil.example"
    pre = client.options("/menu/", headers={"Origin": origin, **PREFLIGHT})
    assert pre.status_code == 400
    get = client.get("/menu/", headers={"Origin": origin})
    assert "access-control-allow-origin" not in get.headers
