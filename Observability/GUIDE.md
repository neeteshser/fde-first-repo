# Day 19: Tracing and observability with Langfuse

Starting point: the Day 18 supervisor workflow (copied here unchanged). We add Langfuse tracing to it, without changing what the workflow does.

## What a trace will look like

```
orchestration-run                        (root span: request in, final answer out, tags)
├─ supervisor -> analyst                 (event: the routing decision and why)
├─ 1 Requirement Analysis                (agent span: time, ERROR if it failed)
│  └─ analyst-llm                        (generation: prompt, output, tokens, cost, latency)
├─ supervisor -> retriever
├─ 2 Knowledge Retrieval
│  └─ vector_search  x3                  (retriever span: query in, chunks out)
├─ supervisor -> designer
├─ 3 Solution Design
│  └─ designer-llm
└─ supervisor -> finalize
```

## Setup

- Main `.venv` (Python 3.9). Only one install: `pip install langfuse==3.7.0`. It's the newest version that supports Python 3.9, and it adds 4 packages without changing any existing ones.
- Langfuse Cloud (free Hobby plan). Docker isn't installed here, so self-hosting is out.
- The prompts and PDF text go to Langfuse Cloud. That's fine for this public PDF, but think about it before tracing real customer data.

## Steps

1. Langfuse account, keys in `.env`, install, then `check_langfuse.py` (auth check plus a hello trace)
2. `observability.py` (client, prices, cost), plus `@observe` on the two search tools in `tools.py`
3. `graph.py`: a root trace in `run()`, a stage span in `safe()`, and a supervisor event for each decision
4. `agents.py`: each LLM call becomes a generation with latency, tokens and cost, and the timeout lives here now
5. Failure demos plus `run_samples.py` with tags, which sends 6 traces
6. `report.py` reads the traces back through the v2 observations API (Langfuse Cloud removed the old `/traces` API on 2026-11-16) into TRACE_REPORT.md, then we review the dashboard. Traces can take about 10–15 min to show up.
7. OBSERVABILITY_NOTES.md plus screenshots

## Prices used for cost

| Model | Input $/1M | Output $/1M |
|---|---|---|
| openai/gpt-oss-20b (Groq) | 0.075 | 0.30 |
| llama3.2 (local Ollama) | 0 | 0 |
