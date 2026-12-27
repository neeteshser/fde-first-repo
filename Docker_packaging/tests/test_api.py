"""API endpoints through FastAPI's TestClient, with a fake LLM. No API calls, no server needed."""
import pytest
from fastapi.testclient import TestClient

import api

client = TestClient(api.app)
Q = {"request": "What is vector search?"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_ready_never_shows_the_key():
    r = client.get("/ready")
    assert r.json()["ready"] and r.json()["llm_key_set"]
    assert "test-key-not-real" not in r.text


def test_config_without_secrets_in_dev():
    r = client.get("/config")
    assert r.status_code == 200 and "groq_api_key" not in r.json()


@pytest.mark.parametrize("body", [{"request": ""}, {"request": "x" * 1001}, {"question": "hi"},
                                  {"request": "What is RAG?", "admin": True}])
def test_bad_requests_get_422(body, fake_llm):
    assert client.post("/ask", json=body).status_code == 422
    assert fake_llm.calls == 0                                     # rejected before any LLM call


def test_request_id_header():
    assert client.get("/health").headers["x-request-id"].startswith("req-")
    assert client.get("/health", headers={"X-Request-ID": "client-1"}).headers["x-request-id"] == "client-1"
    assert client.get("/health", headers={"X-Request-ID": "bad id <x>"}).headers["x-request-id"].startswith("req-")


def test_ask_returns_answer_and_references(fake_llm):
    r = client.post("/ask", json=Q)
    d = r.json()
    assert r.status_code == 200 and d["status"] == "complete"
    assert d["answer"] and d["references"] and d["trace"]
    assert d["request_id"] == r.headers["x-request-id"]


def test_ask_simulated_outage_falls_back(fake_llm):
    d = client.post("/ask", json={**Q, "simulate": {"llm": ["quota"]}}).json()
    assert d["status"] == "fallback" and d["problems"] == ["analyst: rate_limit"]
    assert fake_llm.calls == 0


def test_prod_hides_dev_features(monkeypatch, fake_llm):
    monkeypatch.setattr(api.settings, "app_env", "prod")
    assert client.get("/config").status_code == 404
    assert client.post("/ask", json={**Q, "simulate": {"llm": ["quota"]}}).status_code == 400
    assert "trace" not in client.post("/ask", json=Q).json()


def test_crash_returns_generic_500(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr(api, "run", boom)
    r = TestClient(api.app, raise_server_exceptions=False).post("/ask", json=Q)
    assert r.status_code == 500 and r.json()["error"] == "internal_error"
    assert "secret internal detail" not in r.text
