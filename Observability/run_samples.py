import json
import time
from datetime import datetime, timezone

from graph import run
from observability import langfuse
from tools import MODEL

SAMPLES = [
    ("Design: normal path",
     "We run an online store. Users search by exact product names and also by vague "
     "descriptions like 'shoes for rainy days'. Recommend a search approach.", ""),
    ("Question: normal path", "What is the difference between semantic and vector search?", ""),
    ("Off-topic", "Recommend a good pizza recipe.", ""),
    ("Tool failure -> fallback", "What is vector search?", "retriever_error"),
    ("LLM timeout -> partial", "What is vector search?", "designer_timeout"),
]

runs = []
log = ["# Execution log: Day 19", "", f"Model: {MODEL}", ""]

for i, (case, request, demo) in enumerate(SAMPLES, start=1):
    started = datetime.now(timezone.utc).isoformat()
    t = time.time()
    r = run(request, demo, case=case, tags=("day19",))
    secs = round(time.time() - t, 1)
    url = langfuse.get_trace_url(trace_id=r["trace_id"])

    print(f"{i}. {case}: {r['status']} in {secs}s")
    runs.append({"case": case, "status": r["status"], "trace_id": r["trace_id"],
                 "started": started, "seconds": secs, "url": url})
    log += [f"## {i}. {case}", "", f"- Status: {r['status']} in {secs}s",
            f"- Trace: {url}", "", "```", *r["trace"], "```", ""]
    if r.get("errors"):
        log += ["Errors:", *[f"- {e[:200]}" for e in r["errors"]], ""]

json.dump(runs, open("runs.json", "w"), indent=2)
open("EXECUTION_LOG.md", "w").write("\n".join(log))
print("\nSaved runs.json and EXECUTION_LOG.md. Langfuse may take ~10-15 min to show them.")