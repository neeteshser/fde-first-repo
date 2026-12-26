# Day 23: Reliability

The Day 18 supervisor workflow (analyst → retriever → designer), made resilient to failures. The starting files (state, tools, agents, graph) are copied from Evaluation/ unchanged.

## How a call is protected

Every LLM call and every search goes through `reliability.call()`:

```
cache hit? ──yes──► return the cached copy
   │ no
rate limiter (LLM only: 20 calls a minute)
   │
retry loop (up to 4 attempts, waits 1s, 2s, 4s)
   └─ timeout per attempt (LLM 30s, search 5s)
        └─ the real call
```

If an agent still fails after its retries, the graph decides what happens next:

| What failed | What happens | Status |
|---|---|---|
| vector search | keyword search instead | complete |
| designer LLM | references found so far | partial |
| analyst LLM (quota, bad key, outage) | fixed text + keyword-matched pages, no LLM | fallback |

## Error types

| Kind | Example | Retry? |
|---|---|---|
| rate_limit | Groq 429 | yes, waits for `retry-after` (gives up if over 30s, which means the daily quota is gone) |
| timeout | the call took too long | yes |
| unavailable | connection error, 5xx | yes |
| invalid_response | bad JSON, empty output, the gpt-oss tool-call glitch | yes |
| bad_request | 400, 401 bad key | no, it will never work |
| unknown | a bug in our code | no |

## Files

| File | What it does |
|---|---|
| reliability.py | request IDs, JSON logs, error types, retry, backoff, timeout, rate limiter, cache, fault injection |
| tools.py / agents.py | every search and LLM call goes through `call()`; ChatGroq's own retries are turned off |
| graph.py | request ID in state, structured errors, deterministic fallback |
| run_reliability.py | 10 live scenarios with simulated failures → reliability_results.json |
| logs/reliability.log | one JSON line per event, each with a request ID |
| tests/ | offline tests: no API calls, no real waiting |

## Steps

Use the main `.venv` (Python 3.9). Nothing new to install.

1. `reliability.py` part 1: request IDs, logs, error types
2. `reliability.py` part 2: retry, backoff, rate-limit handling
3. `reliability.py` part 3: timeouts, rate limiter, cache, fault injection, `call()`
4. Wire `tools.py`, `agents.py` and `state.py`
5. `graph.py`: request IDs, structured errors, fallback
6. `run_reliability.py`, about 20 Groq calls
7. Tests: `pytest -q`

## Groq budget

About 20 calls per `run_reliability.py` run (gpt-oss-20b: 100 a day, 8000 tokens a minute). The tests make 0 calls.
