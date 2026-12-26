"""Reliability tests: retries, backoff, timeouts, rate limits, errors, fallback, cache. No API calls."""
import json
import os
import time

import groq
import httpx
import pytest

import agents
import graph
import reliability as rel
from agents import Design, Spec


def groq_error(cls, status, headers=None, message="simulated"):
    """A real Groq SDK exception, the same type the live API raises."""
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return cls(message, response=httpx.Response(status, headers=headers or {}, request=req), body=None)


class Flaky:
    """Fails with the given errors in order, then returns 'ok'."""
    def __init__(self, *errors):
        self.errors, self.calls = list(errors), 0

    def __call__(self):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


# ---------- Steps 1 + 2: retry with exponential backoff ----------
def test_retry_recovers_after_transient_errors(clean):
    fn = Flaky(ConnectionError("blip"), ConnectionError("blip"))
    assert rel.retry(fn, "test") == "ok"
    assert fn.calls == 3 and clean == [1, 2]                      # waited 1s, then 2s


def test_backoff_is_1_2_4_then_gives_up(clean):
    fn = Flaky(*[ConnectionError("down")] * 10)
    with pytest.raises(rel.Unavailable):
        rel.retry(fn, "test")
    assert fn.calls == 4 and clean == [1, 2, 4]                   # 1 try + 3 retries


def test_backoff_is_capped():
    assert [rel.backoff(n) for n in range(1, 7)] == [1, 2, 4, 8, 8, 8]


@pytest.mark.parametrize("err", [rel.BadRequest("401 bad key"), groq_error(groq.AuthenticationError, 401),
                                 groq_error(groq.BadRequestError, 400), RuntimeError("bug")])
def test_permanent_errors_are_not_retried(clean, err):
    fn = Flaky(err)
    with pytest.raises(rel.AgentError):
        rel.retry(fn, "test")
    assert fn.calls == 1 and clean == []


# ---------- Step 4: rate limits ----------
def test_rate_limit_waits_for_retry_after(clean):
    fn = Flaky(groq_error(groq.RateLimitError, 429, {"retry-after": "7"}))
    assert rel.retry(fn, "test") == "ok"
    assert clean == [7.0]                                         # server's 7s beats our 1s


def test_rate_limit_without_header_uses_backoff(clean):
    fn = Flaky(groq_error(groq.RateLimitError, 429), groq_error(groq.RateLimitError, 429))
    assert rel.retry(fn, "test") == "ok" and clean == [1, 2]


def test_daily_quota_is_not_waited_for(clean):
    fn = Flaky(groq_error(groq.RateLimitError, 429, {"retry-after": "3600"}))
    with pytest.raises(rel.RateLimited):
        rel.retry(fn, "test")
    assert fn.calls == 1 and clean == []                          # fail fast -> fallback


def test_client_side_limiter_waits_when_full(monkeypatch):
    now, waits = [0.0], []

    def fake_sleep(s):                                            # time passes while we wait
        waits.append(s)
        now[0] += s
    monkeypatch.setattr(rel, "sleep", fake_sleep)
    lim = rel.RateLimiter(max_calls=3, per_seconds=60, clock=lambda: now[0])
    for _ in range(4):                                            # 4th call in the same minute
        lim.acquire()
    assert waits == [60.0]


# ---------- Step 3: timeouts ----------
def test_timeout_stops_a_hanging_call():
    start = time.time()
    with pytest.raises(rel.Timeout):
        rel.with_timeout(lambda: time.sleep(2), 0.3)
    assert time.time() - start < 1


def test_fault_can_target_one_agent():
    rel.set_faults({"designer.llm": ["unavailable"]})
    rel.current_agent.set("analyst")
    rel.inject("llm")                                             # analyst: no fault
    rel.current_agent.set("designer")
    with pytest.raises(ConnectionError):
        rel.inject("llm")


def test_hang_then_recover(clean, monkeypatch):
    monkeypatch.setitem(rel.TIMEOUTS, "keyword_search", 0.3)
    rel.set_faults({"keyword_search": ["hang"]})
    assert rel.call("keyword_search", lambda: "ok") == "ok"
    kinds = [e.get("kind") for e in rel.EVENTS if e["event"] == "error"]
    assert kinds == ["timeout"] and clean == [1]


# ---------- Step 6: error classification and safe messages ----------
@pytest.mark.parametrize("err, kind", [
    (groq_error(groq.RateLimitError, 429), "rate_limit"),
    (groq_error(groq.InternalServerError, 503), "unavailable"),
    (groq_error(groq.AuthenticationError, 401), "bad_request"),
    (groq_error(groq.BadRequestError, 400), "bad_request"),
    (TimeoutError("slow"), "timeout"),
    (ConnectionError("refused"), "unavailable"),
    (ValueError("bad json"), "invalid_response"),
    (RuntimeError("?"), "unknown"),
])
def test_classify(err, kind):
    assert rel.classify(err).kind == kind


def test_groq_tool_call_glitch_is_retryable():
    err = rel.classify(groq_error(groq.BadRequestError, 400, message="Tool choice is none, but model called a tool"))
    assert err.kind == "invalid_response" and err.retryable


def test_error_messages_hide_keys():
    msg = rel.safe_message(ValueError("bad key gsk_abcdefghijklmnop1234 used"))
    assert "gsk_" not in msg and "[REDACTED]" in msg


# ---------- Step 5: request ids and logs ----------
def test_request_ids_are_unique():
    assert len({rel.new_request_id() for _ in range(1000)}) == 1000


def test_events_carry_request_id_and_are_json():
    rel.request_id.set("req-test1234")
    rec = rel.event("call", op="llm")
    assert rec["request_id"] == "req-test1234"
    assert json.loads(json.dumps(rec))["event"] == "call"


def test_request_id_survives_timeout_thread():
    rel.request_id.set("req-thread01")
    assert rel.with_timeout(lambda: rel.request_id.get(), 1) == "req-thread01"


# ---------- Step 8: cache ----------
def test_cache_hit_skips_the_call():
    fn = Flaky()
    assert rel.call("keyword_search", fn, cache_key="k") == "ok"
    assert rel.call("keyword_search", fn, cache_key="k") == "ok"
    assert fn.calls == 1 and rel.cache.hits == 1


def test_failures_are_not_cached():
    with pytest.raises(rel.BadRequest):
        rel.call("keyword_search", Flaky(rel.BadRequest("no")), cache_key="k2")
    assert rel.cache.get("k2") == (False, None)


def test_cache_expires_and_evicts():
    now = [0.0]
    c = rel.TTLCache(maxsize=2, ttl=10, clock=lambda: now[0])
    c.set("a", 1); c.set("b", 2); c.set("c", 3)                   # "a" evicted (least recently used)
    assert c.get("a") == (False, None) and c.get("b") == (True, 2)
    now[0] = 11
    assert c.get("b") == (False, None)                            # expired


def test_cache_returns_a_copy():
    rel.cache.set("refs", [{"page": 1}])
    rel.cache.get("refs")[1][0]["page"] = 99
    assert rel.cache.get("refs")[1][0]["page"] == 1


# ---------- the whole workflow with a fake LLM (Steps 7 + 9) ----------
class FakeLLM:
    calls = 0

    def with_structured_output(self, model, method=None):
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
    FakeLLM.calls = 0
    monkeypatch.setattr(agents, "llm", FakeLLM())
    return FakeLLM


def test_workflow_normal(fake_llm):
    r = graph.run("What is vector search?")
    assert r["status"] == "complete" and fake_llm.calls == 2
    assert r["request_id"] in r["final_output"]


def test_workflow_recovers_from_rate_limits(fake_llm, clean):
    r = graph.run("What is vector search?", faults={"llm": ["rate_limit", "rate_limit"]})
    assert r["status"] == "complete" and clean == [1, 2]


def test_workflow_vector_down_uses_keyword_fallback(fake_llm):
    r = graph.run("What is vector search?", faults={"vector_search": ["unavailable"] * 4})
    assert r["status"] == "complete"
    assert "retriever_fallback(keyword" in " ".join(r["trace"])
    assert r["errors"][0] == {"agent": "retriever", "kind": "unavailable",
                              "message": "Unavailable: ConnectionError: simulated outage"}


def test_workflow_designer_down_returns_partial(fake_llm):
    r = graph.run("What is vector search?", faults={"designer.llm": ["unavailable"] * 4})
    assert r["status"] == "partial" and "References:" in r["final_output"]


@pytest.mark.parametrize("fault", ["quota", "auth"])
def test_llm_down_gives_deterministic_fallback(fake_llm, clean, fault):
    a = graph.run("What is vector search?", faults={"llm": [fault]})
    b = graph.run("What is vector search?", faults={"llm": [fault]})
    assert a["status"] == b["status"] == "fallback"
    assert fake_llm.calls == 0 and clean == []                     # no waiting, no LLM
    body = lambda r: r["final_output"].split("\n\nProblems handled")[0]
    assert body(a) == body(b) and body(a).startswith("STATUS: fallback\n\n" + graph.FALLBACK["llm_down"])
    assert a["request_id"] != b["request_id"]


def test_fallback_when_nothing_matches(fake_llm):
    r = graph.run("zzzz qqqq", faults={"llm": ["auth"]})
    assert graph.FALLBACK["nothing"] in r["final_output"]


def test_user_never_sees_raw_error_text(fake_llm):
    r = graph.run("What is vector search?", faults={"vector_search": ["unavailable"] * 4})
    assert "simulated outage" not in r["final_output"]             # kind only; details are in the log
    assert "retriever: unavailable" in r["final_output"]


def test_second_identical_run_uses_cache(fake_llm):
    graph.run("What is vector search?")
    graph.run("What is vector search?")
    assert fake_llm.calls == 2                                     # second run: 0 LLM calls


def test_retry_after_bad_output_changes_the_prompt(monkeypatch):
    prompts = []

    class BadThenGood:
        def with_structured_output(self, model, method=None):
            class Runner:
                def invoke(self, prompt):
                    prompts.append(prompt)
                    if len(prompts) == 1:
                        raise ValueError("Failed to parse Design")      # e.g. the model echoed the schema
                    return Design(solution="ok (page 1)", covered=[], missing_topics=[])
            return Runner()
    monkeypatch.setattr(agents, "llm", BadThenGood())
    assert agents.structured(Design, "PROMPT").solution == "ok (page 1)"
    assert prompts[0] == "PROMPT" and "Do not return the schema" in prompts[1]


# ---------- results of the live run (Groq) ----------
def test_live_scenarios_all_recovered():
    if not os.path.exists("reliability_results.json"):
        pytest.skip("run python run_reliability.py first")
    data = json.load(open("reliability_results.json"))
    assert [s["id"] for s in data["scenarios"] if not s["ok"]] == []
    assert data["fallback_deterministic"]
