import time

from graph import run, MAX_STEPS, MAX_RETRIEVAL_ROUNDS, WORKFLOW_TIMEOUT
from tools import USE_OLLAMA

SAMPLES = [
    ("Design: normal path",
     "We run an online store. Users search by exact product names and also by vague "
     "descriptions like 'shoes for rainy days'. Recommend a search approach.", ""),
    ("Question: normal path", "What is the difference between semantic and vector search?", ""),
    ("Off-topic", "Recommend a good pizza recipe.", ""),
    ("Retriever crash -> fallback", "What is vector search?", "retriever_error"),
    ("Designer timeout -> partial", "What is vector search?", "designer_timeout"),
]

model = "Ollama llama3.2" if USE_OLLAMA else "Groq gpt-oss-20b"
md = ["# Sample results: Day 18 orchestration", "",
      f"Model: {model}. Limits: {MAX_STEPS} steps, {MAX_RETRIEVAL_ROUNDS} retrieval rounds, "
      f"{WORKFLOW_TIMEOUT}s workflow, 45s per LLM call, 1 retry per agent.", "",
      "| # | Case | Status | Steps | Rounds | Errors | Time |", "|---|---|---|---|---|---|---|"]
details = []

for i, (case, request, demo) in enumerate(SAMPLES, start=1):
    t = time.time()
    r = run(request, demo)
    secs = round(time.time() - t)
    print(f"\n### {i}. {case}: {r['status']} ({secs}s)")
    print("\n".join(r["trace"]))

    md.append(f"| {i} | {case} | {r['status']} | {r.get('steps', 0)} | "
              f"{r.get('retrieval_rounds', 0)} | {len(r.get('errors', []))} | {secs}s |")
    details += [f"## {i}. {case}", "", f"**Request:** {request}" + (f"  (demo: `{demo}`)" if demo else ""),
                "", "**Path:**", "```", *r["trace"], "```", "", "**Final output:**", "```",
                r["final_output"], "```", ""]

with open("SAMPLE_RESULTS.md", "w") as f:
    f.write("\n".join(md + [""] + details))
print("\nSaved SAMPLE_RESULTS.md")