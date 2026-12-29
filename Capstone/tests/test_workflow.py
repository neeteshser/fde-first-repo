"""LangGraph workflow with a fake LLM and the real RAG + MCP server."""
import pytest

import graph

REQ = "Bank wants an IVR menu and a callback when the wait is over 5 minutes."
BAD_STEP = {"title": "Made up", "cxone_feature": "?", "details": "?", "citations": ["nowhere#9"]}


def test_happy_path(fake_llm, mcp):
    s = graph.run(REQ)
    assert s["status"] == "complete"
    assert [t.split("(")[0] for t in s["trace"]] == ["analyse", "retrieve", "draft", "validate", "finalize"]
    assert s["trace"][1].startswith("retrieve(mcp,") and s["warnings"] == []
    assert {c["topic"] for c in s["checklists"]} == {"ivr", "callback"}
    assert all(set(st["citations"]) <= {x["id"] for x in s["sources"]} for st in s["plan_steps"])


def test_bad_citation_gets_one_redraft(fake_llm, mcp):
    fake_llm.drafts = [{"summary": "x", "risks": [], "steps": [BAD_STEP, BAD_STEP]}]
    s = graph.run(REQ)
    assert s["status"] == "complete" and s["drafts"] == 2
    assert "fix them" in fake_llm.prompts[-1]                  # the problems were sent back to the drafter


def test_still_bad_after_redraft_needs_review(fake_llm, mcp):
    bad = {"summary": "x", "risks": [], "steps": [BAD_STEP, BAD_STEP]}
    fake_llm.drafts = [bad, bad]
    s = graph.run(REQ)
    assert s["status"] == "needs_review"
    assert any(r.startswith("Validation:") for r in s["risks"])


def test_out_of_scope(fake_llm, mcp):
    fake_llm.in_scope = False
    s = graph.run("Write me a poem about the sea")
    assert s["status"] == "out_of_scope" and s["plan_steps"] == [] and fake_llm.calls == 1


def test_llm_down_gives_fallback_with_checklists(fake_llm, mcp):
    s = graph.run(REQ, faults={"llm": ["quota"]})          # run() sets the faults for this run only
    assert s["status"] == "fallback" and s["warnings"] == ["analyse failed: rate_limit"]
    assert {c["topic"] for c in s["checklists"]} >= {"ivr", "callback"} and s["sources"]


def test_mcp_down_uses_local_tools(fake_llm, mcp, monkeypatch):
    monkeypatch.setattr(mcp, "session", None)
    s = graph.run(REQ)
    assert s["status"] == "complete" and s["trace"][1].startswith("retrieve(local,")
    assert any("used local fallback" in w for w in s["warnings"])


def test_follow_up_remembers_the_session(fake_llm, mcp):
    first = graph.run(REQ)
    second = graph.run("Also add web chat for the same customers.", session_id=first["session_id"])
    assert second["turn"] == 2 and "web chat" in second["spec"]["features"]
    assert "follow-up" in fake_llm.prompts[-2]                  # the analyst saw the earlier spec
    assert "previous plan had these steps" in fake_llm.prompts[-1]
    assert [h["turn"] for h in second["history"]] == [1, 2]


def test_unknown_session_is_refused(fake_llm):
    with pytest.raises(KeyError):
        graph.run(REQ, session_id="ses-000000000000")


def test_old_sessions_expire(fake_llm, mcp):
    sid = graph.run(REQ)["session_id"]
    graph.SESSIONS[sid] -= 2 * 3600
    graph.expire_sessions()
    assert graph.get_session(sid) is None
