"""Tool correctness: right tool chosen, valid inputs, results handled correctly."""
import time

import pytest

import agents
from graph import safe, supervisor
from tools import THRESHOLD, keyword_search, vector_search


# ---------- the tools themselves ----------
def test_vector_search_result_shape():
    hits = vector_search("how does hybrid search work", k=3)
    assert 0 < len(hits) <= 3
    for h in hits:
        assert set(h) == {"page", "score", "text", "source"}
        assert 1 <= h["page"] <= 12
        assert h["score"] >= THRESHOLD
        assert h["source"] == "vector"


def test_vector_search_off_topic_returns_nothing():
    assert vector_search("best pizza dough recipe") == []


def test_keyword_search_finds_exact_term():
    hits = keyword_search("Boolean")
    assert hits and all("boolean" in h["text"].lower() for h in hits)


# ---------- tool selection: the supervisor picks the right next step ----------
BASE = {"started_at": time.time(), "steps": 0, "retries": {}}
SPEC = {"request_type": "question", "objectives": [], "constraints": [], "topics": ["x"]}
REFS = [{"page": 1, "score": 0.8, "text": "t", "source": "vector"}]


@pytest.mark.parametrize("state, expected", [
    ({}, "analyst"),
    ({"spec": {**SPEC, "request_type": "off_topic"}}, "finalize"),
    ({"spec": SPEC, "queries": ["x"]}, "retriever"),
    ({"spec": SPEC, "queries": ["x"], "retries": {"retriever": 1}}, "retriever"),           # retry once
    ({"spec": SPEC, "queries": ["x"], "retries": {"retriever": 2}}, "retriever_fallback"),  # then fallback
    ({"spec": SPEC, "queries": [], "references": []}, "finalize"),                          # nothing found
    ({"spec": SPEC, "references": REFS}, "designer"),
    ({"spec": SPEC, "references": REFS, "design": {"refs_used": 1}}, "finalize"),
    ({"spec": SPEC, "references": REFS * 2, "design": {"refs_used": 1}}, "designer"),       # new refs
    ({"steps": 10}, "finalize"),                                                            # step limit
    ({"started_at": time.time() - 999}, "finalize"),                                        # timeout
], ids=["no-spec", "off-topic", "search", "retry", "fallback", "no-refs", "design",
        "done", "redesign", "step-limit", "timeout"])
def test_supervisor_routes(state, expected):
    assert supervisor({**BASE, **state})["next"] == expected


# ---------- tool inputs and outputs inside the retriever agent ----------
def test_retriever_sends_each_query_and_dedups(monkeypatch):
    seen = []

    def fake_search(q):
        seen.append(q)
        return [{"page": 2, "score": 0.9, "text": "same chunk", "source": "vector"}]

    monkeypatch.setattr(agents, "vector_search", fake_search)
    out = agents.retriever({"queries": ["lexical search", "keyword matching"], "references": []})
    assert seen == ["lexical search", "keyword matching"]     # every query, in order
    assert len(out["references"]) == 1                         # duplicate chunk kept once
    assert out["queries"] == [] and out["retrieval_rounds"] == 1


def test_tool_failure_is_caught_not_raised():
    out = safe("retriever", agents.retriever)({"demo": "retriever_error", "queries": ["x"]})
    assert out["retries"]["retriever"] == 1
    assert "ConnectionError" in out["errors"][0]