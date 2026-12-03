import jwt

from app.core.config import settings


def test_login_success_returns_valid_token(client):
    r = client.post("/token", data={"username": "neetesh", "password": "secret123"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    claims = jwt.decode(body["access_token"], settings.secret_key, algorithms=["HS256"])
    assert claims["sub"] == "neetesh"
    assert "exp" in claims


def test_login_wrong_password(client):
    r = client.post("/token", data={"username": "neetesh", "password": "wrong"})
    assert r.status_code == 401
    assert r.json() == {"detail": "Invalid credentials"}
    assert r.headers["www-authenticate"] == "Bearer"


def test_login_unknown_user_same_response_as_wrong_password(client):
    r = client.post("/token", data={"username": "nobody", "password": "x"})
    assert r.status_code == 401
    assert r.json() == {"detail": "Invalid credentials"}


def test_login_requires_form_data_not_json(client):
    r = client.post("/token", json={"username": "neetesh", "password": "secret123"})
    assert r.status_code == 422
