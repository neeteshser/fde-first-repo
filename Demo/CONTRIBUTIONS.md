# My contributions

I built this project on my own, day by day from Dec 13 to Dec 28. I used an AI coding assistant as a
pair programmer; I typed, ran, debugged and tested every part myself, and the design choices are mine.

## What I say in the demo (7:00–8:00)

"Everything you saw, I built. The workflow, the MCP server, the search, the guard, the API, and the tests.
The evidence is in the repo: one commit per stage, 65 tests, and a defect log from my own validation.
The part I'm proudest of is the validation step: I tested my own system like an outsider, found 11 defects,
including two critical security ones, and fixed 8 of them before this demo."

## What I built

| Area | What | Where |
|---|---|---|
| Workflow | LangGraph: analyse → retrieve → draft → validate → finalize, with a redraft loop and sessions | `Capstone/graph.py` |
| LLM agents | Structured-output prompts for the spec and the plan, customer text fenced as data | `Capstone/agents.py` |
| Tools | MCP server with 2 read-only tools, plus a client with a local fallback | `Capstone/mcp_server.py`, `mcp_client.py` |
| Search | Hybrid RAG (vector + keyword) over 23 CXone doc sections | `Capstone/rag.py`, `knowledge/` |
| Safety | Injection blocking, card/email/phone redaction (Luhn check for cards) | `Capstone/guard.py` |
| Reliability | Retry with backoff, timeouts, 1-hour cache, fault injection, fallback plans | `Capstone/reliability.py` |
| API + UI | FastAPI with validation, one error format, health/ready checks, a simple web page | `Capstone/api.py`, `static/` |
| Tests | 65 automated tests across 7 files | `Capstone/tests/` |
| Delivery | Docker image and a CI pipeline (lint, tests, dependency audit, docker build) | `.github/workflows/ci.yml` |
| Design docs | HLD, sequence and workflow diagrams, trade-offs, threat model, cost estimate | `System_design/` |

About 1,200 lines of app code and 500 lines of tests in the capstone.

## Evidence

- **Commits:** `f755ab3` system design (Dec 26), `f42bae7` capstone build (Dec 27), `7b30e0b` validation and
  fixes (Dec 28). The earlier commits (Dec 13–25) are the building blocks: LangGraph, MCP, multi-agent,
  observability, evaluation, security, guardrails, reliability, Docker, CI.
- **Tests:** `Validation/evidence/regression_before.txt` (54 passed, 10 failed) → `regression_after.txt`
  (65 passed, lint clean).
- **Defects:** `Validation/DEFECTS.md`, 11 found, 8 fixed (both criticals included), 3 open and documented.
- **Live results:** `Capstone/DEMO_RESULTS.md`, `Validation/ACCEPTANCE_RESULTS.md`.
