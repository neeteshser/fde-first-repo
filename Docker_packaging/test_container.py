"""Test the running container from outside, like a real client. Usage: python test_container.py [dev|prod] [base_url]"""
import json
import sys
import time

import httpx

MODE = sys.argv[1] if len(sys.argv) > 1 else "dev"
BASE = sys.argv[2] if len(sys.argv) > 2 else ("http://localhost:8000" if MODE == "dev" else "http://localhost:8001")
client = httpx.Client(base_url=BASE, timeout=120)
rows = []


def check(name, method, path, expect_status, body=None, headers=None, test=None):
    start = time.time()
    r = client.request(method, path, json=body, headers=headers or {})
    secs = round(time.time() - start, 2)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:80]
    ok = bool(r.status_code == expect_status and (test is None or test(r, data)))
    rows.append({"mode": MODE, "check": name, "request": f"{method} {path}", "expected": expect_status,
                 "got": r.status_code, "ok": ok, "seconds": secs, "request_id": r.headers.get("x-request-id"),
                 "response": data})
    print(f"{'ok  ' if ok else 'FAIL'} {name:42} {method:4} {path:8} -> {r.status_code} ({secs}s)")
    return data


Q = {"request": "What is vector search?"}
check("health", "GET", "/health", 200, test=lambda r, d: d["status"] == "ok")
check("ready: index loaded, key set (not shown)", "GET", "/ready", 200,
      test=lambda r, d: d["ready"] and d["llm_key_set"] and "gsk_" not in r.text)
check("unknown path", "GET", "/nope", 404)
check("request id is returned", "GET", "/health", 200, test=lambda r, d: r.headers["x-request-id"].startswith("req-"))
check("client request id is kept", "GET", "/health", 200, headers={"X-Request-ID": "client-123"},
      test=lambda r, d: r.headers["x-request-id"] == "client-123")
check("odd request id is replaced", "GET", "/health", 200, headers={"X-Request-ID": "bad id <script>"},
      test=lambda r, d: r.headers["x-request-id"].startswith("req-"))
check("empty request -> 422", "POST", "/ask", 422, body={"request": ""})
check("too long request -> 422", "POST", "/ask", 422, body={"request": "x" * 1001})
check("missing field -> 422", "POST", "/ask", 422, body={"question": "hi"})
check("unknown field -> 422", "POST", "/ask", 422, body={"request": "What is RAG?", "admin": True})

if MODE == "dev":
    check("docs page (dev only)", "GET", "/docs", 200)
    check("config without secrets (dev only)", "GET", "/config", 200,
          test=lambda r, d: d["app_env"] == "dev" and "groq_api_key" not in d and "gsk_" not in r.text)
    check("ask: real answer (Groq)", "POST", "/ask", 200, body=Q,
          test=lambda r, d: d["status"] == "complete" and d["references"] and d["answer"] and d["trace"])
    check("ask again: cache, 0 LLM calls", "POST", "/ask", 200, body=Q,
          test=lambda r, d: d["status"] == "complete" and d["seconds"] < 1)
    check("simulate vector outage -> keyword", "POST", "/ask", 200,     # new question: Q is cached now
          body={"request": "How does semantic search understand meaning?",
                "simulate": {"vector_search": ["unavailable"] * 4}},
          test=lambda r, d: d["status"] == "complete" and "retriever: unavailable" in d["problems"])
    check("simulate quota gone -> fallback", "POST", "/ask", 200,
          body={"request": "hybrid search ranking", "simulate": {"llm": ["quota"]}},
          test=lambda r, d: d["status"] == "fallback" and d["references"] and d["seconds"] < 1)
else:
    check("docs hidden in prod", "GET", "/docs", 404)
    check("config hidden in prod", "GET", "/config", 404)
    check("simulate refused in prod", "POST", "/ask", 400, body={**Q, "simulate": {"llm": ["quota"]}})
    check("ask: real answer, no trace in prod", "POST", "/ask", 200, body=Q,
          test=lambda r, d: d["status"] == "complete" and "trace" not in d)

out = f"container_results_{MODE}.json"
json.dump(rows, open(out, "w"), indent=2)
print(f"\n{sum(r['ok'] for r in rows)}/{len(rows)} passed ({MODE}, {BASE}) -> {out}")
