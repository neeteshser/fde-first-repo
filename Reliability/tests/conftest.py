import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)                                  # tools.py loads search_guide.pdf by relative path
os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")   # offline tests never call Groq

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