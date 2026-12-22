"""Run every golden question through the RAG pipeline and save answers + contexts."""
import json
import sys
import time

from rag import run_rag

RUNS = {"baseline": {"k": 3, "prompt": "v1"},
        "prompt_v2": {"k": 3, "prompt": "v2"}}

name = sys.argv[1] if len(sys.argv) > 1 else "baseline"
limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
cfg = RUNS[name]
golden = json.load(open("golden.json"))[:limit]

rows = []
for g in golden:
    t = time.time()
    out = run_rag(g["question"], **cfg)
    rows.append({**g, "answer": out["answer"], "contexts": out["contexts"],
                 "seconds": round(time.time() - t, 2)})
    print(f"{g['id']} ({rows[-1]['seconds']}s): {out['answer'][:80]!r}")

json.dump({"run": name, "config": cfg, "rows": rows}, open(f"results_{name}.json", "w"), indent=2)
print(f"saved results_{name}.json")
