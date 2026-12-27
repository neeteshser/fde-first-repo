import os
import sys

# CI has no .env and no real key: set safe values BEFORE the app is imported
os.environ["GROQ_API_KEY"] = "test-key-not-real"
os.environ.setdefault("APP_ENV", "dev")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)                                   # the app loads search_guide.pdf by relative path

import pytest  # noqa: E402

import reliability as rel  # noqa: E402


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    """Every test: no real sleeping (waits are recorded), empty cache, no faults, fresh events."""
    waits = []
    monkeypatch.setattr(rel, "sleep", waits.append)
    rel.cache.clear()
    rel.set_faults(None)
    rel.EVENTS.clear()
    rel.llm_limiter.calls.clear()
    yield waits
    rel.set_faults(None)


class FakeLLM:
    """Stands in for Groq: returns fixed, valid answers. Counts calls."""
    calls = 0

    def with_structured_output(self, model, method=None):
        from agents import Design, Spec

        class Runner:
            def invoke(self, prompt):
                FakeLLM.calls += 1
                if model is Spec:
                    return Spec(request_type="question", objectives=["explain vector search"],
                                constraints=[], topics=["vector search"])
                return Design(solution="Vector search compares embeddings (page 4).",
                              covered=["explain vector search"], missing_topics=[])
        return Runner()


@pytest.fixture
def fake_llm(monkeypatch):
    import agents
    FakeLLM.calls = 0
    monkeypatch.setattr(agents, "llm", FakeLLM())
    return FakeLLM
