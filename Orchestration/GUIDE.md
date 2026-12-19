# Day 18 – Agent orchestration (supervisor pattern)

## The shape

```
            ┌──────────── supervisor ────────────┐
            │   (reads state, picks next step)    │
            ▼         ▼            ▼          ▼   ▼
        analyst   retriever   retriever_   designer  finalize → END
                              fallback
            └─────────┴────────────┴──────────┘
                 every worker returns to supervisor
```

| Agent | Stage | Writes to state |
|---|---|---|
| analyst | 1. Requirement analysis | `spec` (request_type, objectives, constraints, topics) |
| retriever | 2. Knowledge retrieval (vector search) | `references` |
| retriever_fallback | 2b. keyword search if vector search keeps failing | `references` |
| designer | 3. Solution design | `design` (solution, covered, missing_topics) |
| finalize | consolidated output | `final_output`, `status` |

The supervisor is plain Python rules, not an LLM: predictable, free and easy to test.

## Safety limits

| Limit | Where | Value |
|---|---|---|
| Bounded loop | supervisor: total steps | `MAX_STEPS = 10` |
| Bounded loop | supervisor: retrieval rounds | `MAX_RETRIEVAL_ROUNDS = 2` |
| Last resort | LangGraph `recursion_limit` | 30 |
| Timeout per LLM call | `with_timeout()` | 45 s |
| Timeout whole workflow | supervisor checks the clock | 180 s |
| Retries | `safe()` wrapper + supervisor | 1 retry per agent, then fallback or finalize |

## Setup

Uses the repo's main `.venv` (Python 3.9). It already has LangGraph, Chroma and the embeddings, so there's nothing to install.
Run everything from inside this folder.

## Steps

| Step | File | What |
|---|---|---|
| 1 | `state.py` | shared state |
| 2 | `tools.py` | LLM switch, timeout helper, vector + keyword search |
| 3 | `agents.py` | analyst, retriever, retriever_fallback, designer |
| 4 | `graph.py` | supervisor, error wrapper, finalize, graph |
| 5 | `run_samples.py` | 5 scenarios → `SAMPLE_RESULTS.md` |
| 6 | `ORCHESTRATION_NOTES.md` + `workflow.svg` | notes + diagram |
