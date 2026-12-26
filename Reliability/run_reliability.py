"""Step 9: run the real workflow (Groq) with simulated failures and record how it recovers."""
import json
import time

import reliability as rel
from graph import run

rel.setup_logging()
Q1, Q2, Q3 = "What is vector search?", "How does hybrid search combine results?", "What is BM25?"

SCENARIOS = [
    # (id, what we simulate, request, faults, timeout overrides, expected status)
    ("S1", "normal run", Q1, {}, {}, "complete"),
    ("S2", "same request again (cache)", Q1, {}, {}, "complete"),
    ("S3", "LLM rate limit (429) twice, then OK", Q2, {"llm": ["rate_limit", "rate_limit"]}, {}, "complete"),
    ("S4", "LLM returns invalid JSON once", Q2, {"llm": ["invalid"]}, {}, "complete"),
    ("S5", "LLM hangs once (timeout)", Q2, {"llm": ["hang"]}, {"llm": 5}, "complete"),
    ("S6", "vector search hangs once (timeout)", Q2, {"vector_search": ["hang"]}, {"vector_search": 1}, "complete"),
    ("S7", "vector search down (all retries fail)", Q2, {"vector_search": ["unavailable"] * 4}, {}, "complete"),
    ("S8", "designer LLM down (all retries fail)", Q2, {"designer.llm": ["unavailable"] * 4}, {}, "partial"),
    ("S9", "LLM daily quota gone (retry-after 1h)", Q3, {"llm": ["quota"]}, {}, "fallback"),
    ("S10", "invalid API key (401)", Q3, {"llm": ["auth"]}, {}, "fallback"),
]
DEFAULT_TIMEOUTS = dict(rel.TIMEOUTS)


def summarize(rid):
    ev = [e for e in rel.EVENTS if e["request_id"] == rid]
    count = lambda name, op=None: sum(1 for e in ev if e["event"] == name and (op is None or e.get("op") == op))
    llm_attempts, llm_faults = count("call", "llm"), count("fault_injected", "llm")
    return {"llm_calls_real": llm_attempts - llm_faults, "llm_attempts": llm_attempts,
            "retries": count("retry"), "waits": [e["wait"] for e in ev if e["event"] == "retry"],
            "recovered": count("recovered"), "timeouts": sum(1 for e in ev if e.get("kind") == "timeout"),
            "cache_hits": count("cache_hit"), "gave_up": count("give_up")}


rows = []
for sid, what, request, faults, timeouts, expect in SCENARIOS:
    if sid != "S2":
        rel.cache.clear()                     # each scenario starts cold, except the cache test
    rel.TIMEOUTS.update(DEFAULT_TIMEOUTS, **timeouts)
    start = time.time()
    result = run(request, faults=faults)
    secs = round(time.time() - start, 1)
    rid = result["request_id"]
    row = {"id": sid, "scenario": what, "request_id": rid, "expected": expect, "status": result["status"],
           "ok": result["status"] == expect, "seconds": secs, **summarize(rid),
           "errors": result.get("errors", []), "trace": result["trace"], "output": result["final_output"]}
    rows.append(row)
    print(f"{'ok  ' if row['ok'] else 'MISS'} {sid:3} {what:40} status={row['status']:9} {secs:5}s "
          f"llm={row['llm_calls_real']} retries={row['retries']} waits={row['waits']} cache={row['cache_hits']}")
rel.TIMEOUTS.update(DEFAULT_TIMEOUTS)

# the fallback must be deterministic: same request -> same answer (apart from the request id)
strip = lambda r: r["output"].split("\n\nProblems handled")[0]
by_id = {r["id"]: r for r in rows}
same = strip(by_id["S9"]) == strip(by_id["S10"])
print(f"\nfallback deterministic (S9 vs S10): {same}")
json.dump({"scenarios": rows, "fallback_deterministic": same}, open("reliability_results.json", "w"), indent=2)
print(f"{sum(r['ok'] for r in rows)}/{len(rows)} recovered as expected -> reliability_results.json, logs/reliability.log")
