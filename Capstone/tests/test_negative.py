"""Negative: missing or bad input, unknown paths, unsupported requests and missing documents fail cleanly."""
import pytest

import graph

REQ = {"requirement": "Bank wants an IVR menu and a callback when the wait is over 5 minutes."}


def error_of(r):
    return r.json()["error"]["code"]


@pytest.mark.parametrize("payload", [
    {"requirement": "             "},                 # only spaces
    {"requirement": "   short    "},                  # under 10 characters once trimmed
    {"requirement": 12345678901},                     # wrong type
    {"requirement": None},
])
def test_bad_requirement_is_422_without_llm_call(client, fake_llm, payload):
    r = client.post("/v1/plans", json=payload)
    assert r.status_code == 422 and error_of(r) == "invalid_input" and fake_llm.calls == 0


def test_broken_json_is_422(client, fake_llm):
    r = client.post("/v1/plans", content="{not json", headers={"content-type": "application/json"})
    assert r.status_code == 422 and error_of(r) == "invalid_input"


@pytest.mark.parametrize("method, path, status, code", [
    ("GET", "/v1/plan", 404, "not_found"),
    ("GET", "/v1/plans", 405, "method_not_allowed"),
    ("GET", "/v1/sessions/../../.env", 404, "not_found"),
])
def test_unknown_routes_use_the_standard_error_format(client, method, path, status, code):
    r = client.request(method, path)
    assert r.status_code == status and error_of(r) == code and r.json()["error"]["request_id"]


def test_deleted_session_cannot_be_continued(client, fake_llm):
    sid = client.post("/v1/plans", json=REQ).json()["session_id"]
    client.delete(f"/v1/sessions/{sid}")
    r = client.post("/v1/plans", json={**REQ, "session_id": sid})
    assert r.status_code == 404 and error_of(r) == "session_not_found"


def test_unsupported_request_is_out_of_scope(client, fake_llm):
    fake_llm.in_scope = False
    body = client.post("/v1/plans", json={"requirement": "Write me a poem about the sea, please."}).json()
    assert body["status"] == "out_of_scope" and body["steps"] == [] and body["sources"] == []
    assert fake_llm.calls == 1                                     # no drafting for out-of-scope


def test_no_matching_documents_needs_review(client, fake_llm, monkeypatch):
    real = graph.tool
    monkeypatch.setattr(graph, "tool", lambda name, local, **a: ([], None) if name == "search_documents"
                        else real(name, local, **a))
    body = client.post("/v1/plans", json=REQ).json()
    assert body["status"] == "needs_review" and body["sources"] == []
    assert any(r.startswith("Validation:") for r in body["risks"])  # flagged, not presented as done
