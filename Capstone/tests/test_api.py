"""API contract: endpoints, schemas, errors and sessions through FastAPI's TestClient."""
import pytest
from fastapi.testclient import TestClient

import api

REQ = {"requirement": "Bank wants an IVR menu and a callback when the wait is over 5 minutes."}


@pytest.fixture(scope="module")
def client(mcp):
    """The app with the shared MCP server (the lifespan would start a second one)."""
    start, stop = api.mcp_tools.start, api.mcp_tools.stop
    api.mcp_tools.start = api.mcp_tools.stop = lambda *a, **k: None
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c
    api.mcp_tools.start, api.mcp_tools.stop = start, stop


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/ready").json()
    assert r["ready"] and r["mcp_connected"] and r["knowledge_sections"] >= 20


def test_plan_matches_the_contract(client, fake_llm):
    r = client.post("/v1/plans", json=REQ)
    body = r.json()
    assert r.status_code == 200 and body["status"] == "complete" and body["turn"] == 1
    assert body["session_id"].startswith("ses-") and r.headers["X-Request-ID"] == body["request_id"]
    assert set(body) >= {"requirements", "summary", "steps", "risks", "checklists", "sources", "warnings"}
    assert body["steps"][0]["citations"] and body["sources"][0]["id"]


@pytest.mark.parametrize("payload, field", [
    ({"requirement": "short"}, "requirement"),
    ({**REQ, "admin": True}, "admin"),
    ({**REQ, "session_id": "not-a-session"}, "session_id"),
    ({"requirement": "x" * 5000}, "requirement"),
    ({}, "requirement"),
])
def test_invalid_input_gets_422_in_one_format(client, fake_llm, payload, field):
    r = client.post("/v1/plans", json=payload)
    err = r.json()["error"]
    assert r.status_code == 422 and err["code"] == "invalid_input" and err["message"].startswith(field)
    assert fake_llm.calls == 0


def test_unknown_session_404(client, fake_llm):
    r = client.post("/v1/plans", json={**REQ, "session_id": "ses-000000000000"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "session_not_found"


def test_session_flow(client, fake_llm):
    sid = client.post("/v1/plans", json=REQ).json()["session_id"]
    second = client.post("/v1/plans", json={"requirement": "Also add web chat please.", "session_id": sid})
    assert second.json()["turn"] == 2
    view = client.get(f"/v1/sessions/{sid}").json()
    assert [t["turn"] for t in view["turns"]] == [1, 2] and "web chat" in view["requirements"]["features"]
    assert client.delete(f"/v1/sessions/{sid}").status_code == 204
    assert client.get(f"/v1/sessions/{sid}").status_code == 404


def test_simulate_blocked_in_prod(client, fake_llm, monkeypatch):
    monkeypatch.setattr(api.settings, "app_env", "prod")
    r = client.post("/v1/plans", json={**REQ, "simulate": {"llm": ["quota"]}})
    assert r.status_code == 400 and r.json()["error"]["code"] == "simulate_not_allowed"


def test_crash_gives_generic_500(client, fake_llm, monkeypatch):
    monkeypatch.setattr(api.graph, "run", lambda *a, **k: 1 / 0)
    r = client.post("/v1/plans", json=REQ)
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
    assert "division" not in r.text
