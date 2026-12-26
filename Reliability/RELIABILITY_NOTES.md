# Reliability Notes – Day 23

I took the Day 18 supervisor workflow (analyst → retriever → designer) and made it survive failures: slow calls, rate limits, outages, bad output and a dead API key. Before today, one Groq hiccup could end a run. Now every failure is retried, worked around or answered with a fixed fallback, and every step is logged with a request ID.

## How a call is protected

Every LLM call and every search goes through one function, `reliability.call()`:

```
cache hit? → return the cached copy
rate limiter (LLM only, 20 calls a minute)
retry loop: up to 4 attempts, waits 1s → 2s → 4s
  timeout per attempt (LLM 30s, search 5s)
    the real call
```

I turned off ChatGroq's own retries (`max_retries=0`). Otherwise both layers retry and one failure turns into 12 hidden calls.

## Error types

Every exception is sorted into one kind, and the kind decides what happens.

| Kind | Example | What happens |
|---|---|---|
| rate_limit | Groq 429 | wait for Groq's `retry-after`; if it's over 30s the daily quota is gone, so stop now |
| timeout | the call hangs | retry |
| unavailable | connection error, 5xx | retry |
| invalid_response | bad JSON, schema echoed back | retry with a reminder added to the prompt |
| bad_request | 400, 401 bad key | never retry |
| unknown | a bug in my code | never retry |

## When retries run out

| What failed | Plan B | Status |
|---|---|---|
| vector search | keyword search | complete |
| designer LLM | the references found so far | partial |
| analyst LLM (quota, bad key, outage) | fixed text + pages from keyword search, no LLM | fallback |

The fallback is deterministic: the same question always gives the same answer, it's instant, and it can't hallucinate.

The user sees only the error kind and the request ID ("retriever: unavailable", "Request ID: req-3f9a…"). The full message goes to the log with keys redacted.

## Request IDs and logs

Each run gets an ID like `req-c3f8d96e`. It's stored in a `ContextVar`, so every log line picks it up without passing it around, including lines written inside the timeout thread. `logs/reliability.log` has one JSON line per event: call, error, retry, recovered, cache_hit, throttled, give_up, finished. To follow one request, I filter by its ID.

## Cache

Read-only calls are cached for 1 hour: vector search, keyword search, and LLM calls keyed by the full prompt (safe because temperature is 0). Only successes are cached, so a blip doesn't stick around for an hour. The cache returns copies, so no caller can change what's stored.

## Results

Live run with real Groq and simulated failures (`run_reliability.py`): **10/10 handled as expected.**

| # | Simulated failure | Status | Time | LLM calls | Waits |
|---|---|---|---|---|---|
| S1 | none | complete | 1.7s | 2 | – |
| S2 | same question again | complete | **0.0s** | **0** | – (5 cache hits) |
| S3 | LLM 429 twice | complete | 5.2s | 2 | 1, 2 |
| S4 | LLM invalid JSON once | complete | 4.0s | 2 | 1 |
| S5 | LLM hangs once | complete | 7.9s | 2 | 1 |
| S6 | vector search hangs once | complete | 4.3s | 2 | 1 |
| S7 | vector search down | complete (keyword) | 37.9s | 7 | 1, 2, 4 + real 429s |
| S8 | designer LLM down | partial | 8.1s | 1 | 1, 2, 4 |
| S9 | daily quota gone | fallback | 0.0s | 0 | – (didn't wait 1h) |
| S10 | invalid API key | fallback | 0.0s | 0 | – (no retry) |

S9 and S10 failed for different reasons but gave the exact same answer, which shows the fallback is deterministic.

Real failures in the same run that I did not simulate: 4 Groq 429s (the 8000 tokens a minute limit), 1 invalid JSON from gpt-oss and 1 client-side throttle. All of them recovered.

Offline tests (`pytest`): **42 passed**, with no API calls and no real waiting. The tests use real Groq SDK exceptions (429, 503, 401, 400), so the classifier is tested against what Groq actually raises.

## What went wrong and how I fixed it

- **Retrying the same prompt didn't help.** gpt-oss sometimes sends back the JSON schema instead of an answer. At temperature 0 the same prompt gives the same bad output, so my first run had 3 identical failures and S7 ended as `partial`. Now, from the second attempt on, the prompt gets a short reminder to return real values. On the next run the same failure recovered on attempt 3.
- **Faults leaked between agents.** S8 was meant to break only the designer, but a real 429 made the analyst retry, and its retries used up the designer's faults. Faults can now target one agent (`designer.llm`).
- **A bad test prompt.** My first check sent a bare prompt with no instructions. gpt-oss failed to make JSON 4 times, and the layer did the right thing: it retried with backoff, then raised a clean error.
- **The event logger clashed with a field name.** `event(kind, ...)` broke when I logged `kind=...`. I renamed the parameter to `name`.

## What I learned

- Not every error deserves a retry. Retrying a bad key or a 1-hour quota only wastes time; failing fast and falling back is better.
- Listen to the server. Groq's `retry-after` (5–7s) was a better wait than my own 1s backoff.
- Retry in one place only. Retries in the SDK, in my code and in the graph would multiply.
- A timeout in Python doesn't kill the call: the thread keeps running. The HTTP timeout on the client is what actually closes the connection, so I kept both.
- The free tier's real limit is tokens a minute, not requests. My limiter counts requests, so 429s still happened under load. A token-based limiter would be the next step.
- Fault injection was the most useful part. Without it I would only have seen the happy path, and the 2 bugs I found would have turned up in production.

## Files

- `reliability.py`: request IDs, logs, error types, retry, backoff, timeout, rate limiter, cache, fault injection
- `tools.py`, `agents.py`, `state.py`, `graph.py`: the Day 18 workflow wired to it
- `run_reliability.py` → `reliability_results.json`, `logs/reliability.log`
- `tests/test_reliability.py`
