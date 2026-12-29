import os
import re
import sys

# no real key in tests (unless RUN_LIVE=1): the fake LLM below answers instead of Groq
if not os.environ.get("RUN_LIVE"):
    os.environ["GROQ_API_KEY"] = "test-key-not-real"
os.environ.setdefault("APP_ENV", "dev")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pytest  # noqa: E402

import reliability as rel  # noqa: E402


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    """Every test: no real sleeping, empty cache, no faults."""
    monkeypatch.setattr(rel, "sleep", lambda s: None)
    rel.cache.clear()
    rel.set_faults(None)
    rel.llm_limiter.calls.clear()
    yield
    rel.set_faults(None)


@pytest.fixture(scope="session")
def mcp():
    """One real MCP server process for the whole test run (it holds the embedding model)."""
    from mcp_client import mcp_tools
    if not mcp_tools.up:
        assert mcp_tools.start(), "MCP server did not start"
    yield mcp_tools
    mcp_tools.stop()


@pytest.fixture(scope="session")
def client(mcp):
    """The API through TestClient, using the shared MCP server (the lifespan would start a second one)."""
    from fastapi.testclient import TestClient

    import api
    start, stop = api.mcp_tools.start, api.mcp_tools.stop
    api.mcp_tools.start = api.mcp_tools.stop = lambda *a, **k: None
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c
    api.mcp_tools.start, api.mcp_tools.stop = start, stop


class FakeLLM:
    """Stands in for Groq. Fixed Spec; drafts from a queue (so tests can send bad drafts)."""
    def __init__(self):
        self.calls, self.prompts, self.drafts, self.in_scope = 0, [], [], True

    def with_structured_output(self, model, method=None):
        fake = self

        class Runner:
            def invoke(self, prompt):
                fake.calls += 1
                fake.prompts.append(prompt)
                return fake.answer(model, prompt)
        return Runner()

    def answer(self, model, prompt):
        from agents import Draft, Spec
        if model is Spec:
            chat = "web chat" in prompt.lower()
            return Spec(in_scope=self.in_scope, summary="Bank wants IVR with callback",
                        channels=["voice"] + (["chat"] if chat else []), languages=["English"],
                        features=["IVR menu", "queue callback"] + (["web chat"] if chat else []),
                        integrations=[], compliance=[], open_questions=[],
                        checklist_topics=["ivr", "callback"],
                        search_queries=["IVR menu prompts", "callback when wait is long"])
        if self.drafts:
            return Draft(**self.drafts.pop(0))
        ids = re.findall(r"^\[([a-z_]+#\d+)\]", prompt, re.M)      # cite real sources from the prompt
        return Draft(summary="Use a Studio IVR and queue callback.", risks=[], steps=[
            {"title": "Build the IVR menu", "cxone_feature": "Studio script", "details": "Menu with 4 options.",
             "citations": ids[:1]},
            {"title": "Offer callback", "cxone_feature": "Queue callback", "details": "Offer when EWT > 5 min.",
             "citations": ids[1:2]}])


@pytest.fixture
def fake_llm(monkeypatch):
    import agents
    fake = FakeLLM()
    monkeypatch.setattr(agents, "llm", fake)
    return fake
