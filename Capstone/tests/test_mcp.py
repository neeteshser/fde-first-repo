"""MCP integration: the real server process (with hybrid RAG search), called through the client."""
import time

import pytest

import reliability as rel


def test_server_exposes_both_tools(mcp):
    assert set(mcp.tools) == {"search_documents", "get_checklist"}


@pytest.mark.parametrize("query, expected", [
    ("offer a callback when the wait is long", "queue_callback#1"),
    ("VIP customers to senior agents", "acd_routing#3"),
    ("card payments while recording", "recording_compliance#2"),
    ("read balance from core banking API", "integrations_api#1"),
    ("Spanish and English prompts", "ivr_studio#3"),
])
def test_search_finds_the_right_section(mcp, query, expected):
    hits = mcp.call("search_documents", query=query, top_k=3)
    assert hits[0]["id"] == expected and hits[0]["mode"] == "hybrid"


def test_off_topic_finds_nothing(mcp):
    assert mcp.call("search_documents", query="pizza recipe with cheese", top_k=3) == []


def test_get_checklist(mcp):
    data = mcp.call("get_checklist", topic="compliance", level="basic")
    assert data["topic"] == "compliance" and len(data["items"]) == 3


def test_bad_arguments_are_not_retried(mcp):
    with pytest.raises(rel.BadRequest):
        mcp.call("get_checklist", topic="pizza")
    assert sum(1 for e in rel.EVENTS[-10:] if e["event"] == "retry") == 0


def test_down_server_fails_fast(monkeypatch, mcp):
    monkeypatch.setattr(mcp, "session", None)
    start = time.time()
    with pytest.raises(rel.Unavailable):
        mcp.call("search_documents", query="callback")
    assert time.time() - start < 1
