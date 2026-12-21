# Observability notes (day 19)

I added Langfuse tracing to the Day 18 supervisor workflow. Every run now leaves a trace I can open: which stage ran, how long it took, what each LLM call cost, and where it failed.

![Case 4 trace](trace.svg)

## Setup

- Langfuse Cloud (US region), free plan. Keys in `.env`.
- Python SDK `langfuse==3.7.0`, the last version that supports Python 3.9.
- Model: Groq `openai/gpt-oss-20b`, priced at $0.075 per 1M input tokens and $0.30 per 1M output tokens.

Two things tripped me up. Version 3.7.0 reads `LANGFUSE_HOST`, not `LANGFUSE_BASE_URL` like the current docs say, so with the wrong name it quietly used the EU host and auth failed. And the value I first pasted as the public key was the org ID. A real one starts with `pk-lf-`.

## What gets traced

| What | Langfuse type | Where in code |
|---|---|---|
| The whole run (request, answer, tags, metadata) | span (root) | `run()` in graph.py |
| Each stage: 1 Requirement Analysis, 2 Knowledge Retrieval, 3 Solution Design | agent span | `safe()` in graph.py |
| Each supervisor decision | event | `supervisor()` |
| Each LLM call: prompt, output, tokens, cost, latency | generation | `structured()` in agents.py |
| vector_search and keyword_search | retriever span | `@observe` in tools.py |

I put the stage spans in `safe()` so one change covered all four agents. Failures get `level=ERROR` with the message, and a reply that couldn't be parsed gets `WARNING`. Tags (model, status, demo, `day19`) make the dashboard filterable.

For tokens I had to use `with_structured_output(..., include_raw=True)`. Without it you only get the parsed object, and the token counts are lost. Langfuse doesn't know Groq's price, so I send the cost myself as `cost_details`.

## Sample runs

Five cases, run through `run_samples.py`. The log is in EXECUTION_LOG.md, and `report.py` reads the traces back from Langfuse into TRACE_REPORT.md.

| Case | Before fix | After fix |
|---|---|---|
| Design request | complete, 4.4s, 3 calls | complete, 14.3s, 2 calls |
| Question | complete, 2.4s | complete, 2.8s |
| Off-topic | off_topic, 0.5s | off_topic, 0.7s |
| Tool failure (vector store down) | **partial, 70s, 7 calls** | **complete, 2.7s, 2 calls** |
| LLM timeout (0.05s limit) | partial, 9.0s | partial, 5.5s |
| **Total** | 20,638 tokens, $0.00355 | 8,340 tokens, $0.00142 |

## Failures I could see

- **Tool failure:** two red Knowledge Retrieval spans, then the keyword fallback worked.
- **Timeout:** red designer-llm generations with `TimeoutError`, and the run ended partial with references listed.
- **A real Groq problem I didn't plan for:** gpt-oss sometimes returns the answer wrapped like a JSON schema, `{"description": "", "properties": {...answer...}}`. Parsing fails, so we retry. That happened in 7 of 9 designer replies in the first run. In case 4 it burned 6 calls and 70 seconds and still ended partial. I would never have spotted this from the terminal, where it just said "no Design returned".
- **My own bug got traced too:** the crash from the bad indent in graph.py shows up as an ERROR trace.

## Latency and tokens

- Before the fix, Solution Design took 85% of all stage time. After, the slowest stage was Knowledge Retrieval at 11.5s, but only on the very first search, which looks like the embedding model warming up.
- Requirement Analysis is about 0.7s and retrieval is normally under 1s.
- Output tokens are high for short answers: 2,328 for one design answer. gpt-oss is a reasoning model, and its hidden thinking is billed as output tokens, which cost 4x input.
- Groq latency jumps around. The same kind of call took 1s one time and 15–18s another time.

## Optimizations

Done:
- **Unwrap the schema-shaped reply instead of retrying.** I checked this against the 7 real bad replies stored in Langfuse, and it recovered all 7. After the fix, case 4 went from partial in 70s to complete in 2.7s, and total cost dropped 60%. Part of that is luck, because Groq got the shape wrong less often in the second run. But a bad shape no longer costs a retry.

Next:
- **Load the embedding model at startup** to remove the 11s first-search delay.
- **Lower reasoning effort or cap output tokens on gpt-oss** for the analyst. It only classifies, so it doesn't need long thinking.
- **Make timeouts actually cancel work.** A timed-out call keeps running in its thread, and Groq still bills it, but the trace shows 0 tokens. That's a hidden cost. Setting the client's own timeout (`timeout=` on ChatGroq) to match would help.
- **Alert on WARNING generations.** A spike in unusable replies is the earliest sign a model or prompt changed.

## Langfuse Cloud gotchas

- Traces took 5–15 minutes to show up. The first time I thought export was broken, but the upload was getting HTTP 200 and just sitting in a queue.
- The old read API (`/api/public/traces`) was switched off on 16 Nov 2026. SDK 3.7.0 still calls it, so `report.py` uses the v2 observations endpoint with plain `requests`.
- Prompts and PDF text are sent to Langfuse Cloud. That's fine for this public PDF, but real customer data would need masking or a self-hosted Langfuse.
