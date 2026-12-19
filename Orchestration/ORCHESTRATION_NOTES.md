# Orchestration notes (day 18)

## Workflow

![Orchestration workflow](workflow.svg)

Three stages: requirement analysis, knowledge retrieval and solution design. On day 17 they ran in a fixed line. Now every agent reports back to a supervisor, and the supervisor reads the shared state and decides what runs next.

## Files

- state.py: one shared state for everything (spec, queries, references, design, steps, rounds, retries, errors, trace)
- tools.py: the LLM switch, Chroma vector search, the keyword search fallback and `with_timeout()`
- agents.py: analyst, retriever, retriever_fallback and designer. They do their job and return, and none of them picks the next step.
- graph.py: supervisor, `safe()` wrapper, finalize and the graph
- run_samples.py → SAMPLE_RESULTS.md

## Supervisor

The supervisor is plain if/else rules with no LLM. I wanted it fast, free and predictable, and I can see exactly why it picked something because each decision goes into the trace, like `supervisor -> retriever (retry)`. The safety rules (step limit, timeout) come first, so they always win.

The designer stores `refs_used`. If a second retrieval round finds nothing new, the supervisor skips the redesign and finishes. My first version always redesigned, which wasted an LLM call.

## Limits and timeouts

- 10 agent steps, 2 retrieval rounds and 1 retry per agent
- `recursion_limit=30` as a last safety net
- 45s per LLM call: `with_timeout()` runs the call in a thread and stops waiting after 45s. Python can't kill the thread, so the call keeps running in the background. That's fine for a demo, but a real app should also set the client's own timeout.
- 180s for the whole run, checked by the supervisor before each step

## Errors and fallback

`safe()` wraps every agent. A crash becomes an entry in `errors` and a count in `retries` instead of killing the run. The supervisor then retries once. For the retriever it then switches to keyword search, which needs no embeddings. For the analyst or designer it finishes with what it has.

finalize always gives one answer: a status (complete, complete_with_gaps, partial, no_answer, off_topic or failed), the solution, what's not covered, references with page and score, and the errors it handled.

## Results (Ollama llama3.2, Groq quota was used up)

| Case | Status | Steps | Errors |
|---|---|---|---|
| Design request | complete_with_gaps | 4 | 0 |
| Question | complete_with_gaps | 4 | 0 |
| Pizza (off-topic) | no_answer | 2 | 0 |
| Retriever crash | complete_with_gaps (keyword fallback) | 7 | 2 |
| Designer timeout | partial (refs still listed) | 4 | 2 |

All 5 took the path I expected, and each run took 8–45s.

## What I found

- Safety in layers helped. llama3.2 called the pizza request "design", but retrieval found 0 references, so the supervisor stopped it anyway.
- The orchestration held up, but the model was the weak spot. llama3.2 marked things as "not covered" that the PDF does cover, and drifted off the question once. I want to rerun on Groq when the quota is back.
- The trace was the most useful part. When something looked odd, the trace showed exactly which rule fired.
- Fake failures (the `demo` switch) were the only reliable way to test the error paths. Real errors don't show up when you want them.
