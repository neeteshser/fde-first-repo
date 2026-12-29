"""Functional: requirement intake, knowledge retrieval, solution drafting and the API response, end to end."""
import re

import reliability as rel
from schemas import PlanResponse

REQ = {"requirement": "Bank wants an IVR menu and a callback when the wait is over 5 minutes."}


def test_intake_returns_structured_requirements(client, fake_llm):
    body = client.post("/v1/plans", json=REQ).json()
    req = body["requirements"]
    assert req["summary"] and "voice" in req["channels"]
    assert {"IVR menu", "queue callback"} <= set(req["features"])


def test_retrieval_finds_the_right_documents(client, fake_llm):
    body = client.post("/v1/plans", json=REQ).json()
    docs = {s["id"].split("#")[0] for s in body["sources"]}
    assert {"ivr_studio", "queue_callback"} <= docs
    scores = [s["score"] for s in body["sources"]]
    assert scores == sorted(scores, reverse=True)                 # best source first
    assert {c["topic"] for c in body["checklists"]} == {"ivr", "callback"}


def test_drafter_only_sees_retrieved_sources(client, fake_llm):
    body = client.post("/v1/plans", json=REQ).json()
    in_prompt = set(re.findall(r"^\[([a-z_]+#\d+)\]", fake_llm.prompts[-1], re.M))
    assert in_prompt == {s["id"] for s in body["sources"]}


def test_every_step_cites_a_returned_source(client, fake_llm):
    body = client.post("/v1/plans", json=REQ).json()
    ids = {s["id"] for s in body["sources"]}
    assert len(body["steps"]) >= 2
    assert all(st["citations"] and set(st["citations"]) <= ids for st in body["steps"])


def test_response_matches_the_contract_and_echoes_request_id(client, fake_llm):
    r = client.post("/v1/plans", json=REQ, headers={"X-Request-ID": "e2e-test-001"})
    PlanResponse.model_validate(r.json())                         # raises if a field is missing or wrong
    assert r.headers["X-Request-ID"] == "e2e-test-001" == r.json()["request_id"]


def test_follow_up_extends_the_plan(client, fake_llm):
    sid = client.post("/v1/plans", json=REQ).json()["session_id"]
    body = client.post("/v1/plans", json={"requirement": "Also add web chat please.", "session_id": sid}).json()
    assert body["turn"] == 2 and "chat" in body["requirements"]["channels"]


def test_citations_written_in_brackets_are_accepted(client, fake_llm):
    ids = [s["id"] for s in client.post("/v1/plans", json=REQ).json()["sources"]]
    step = {"title": "IVR", "cxone_feature": "Studio script", "details": "Menu.", "citations": [f"[{ids[0]}]"]}
    bracketed = {"summary": "x", "risks": [], "steps": [step, {**step, "citations": [f" [{ids[1]}] "]}]}
    fake_llm.drafts = [bracketed, bracketed]                       # both drafts use brackets
    rel.cache.clear()                                              # or the first answer comes from the cache
    body = client.post("/v1/plans", json=REQ).json()
    assert body["status"] == "complete" and body["steps"][0]["citations"] == [ids[0]]
