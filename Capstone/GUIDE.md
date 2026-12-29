# Day 27 – Capstone: CXone Implementation Assistant (working build)

One app that joins the earlier days: FastAPI + RAG + LangGraph + MCP + sessions + fallbacks.

```
UI (static/index.html) -> FastAPI /v1/plans -> LangGraph:
   analyse   LLM: requirement -> spec
   retrieve  MCP: search_documents + get_checklist (local fallback if MCP is down)
   draft     LLM: plan, every step cites a source id
   validate  rules: citations must be real -> redraft once if bad
   finalize  complete / needs_review / fallback / out_of_scope
Session state kept per session_id (LangGraph checkpointer)
```

| Step | Files | What |
|---|---|---|
| 1 | .venv, requirements*.txt, config.py, reliability.py, knowledge/ | Setup + sample CXone notes |
| 2 | rag.py | Ingestion + hybrid search |
| 3 | mcp_server.py, mcp_client.py | MCP tools: document search, checklists |
| 4 | agents.py | Requirements Analyst + Solution Drafter |
| 5 | graph.py | Workflow, validation, sessions, fallbacks |
| 6 | schemas.py, api.py | UI/API contract + endpoints |
| 7 | tests/ | Integration tests |
| 8 | static/index.html, scenarios.json, run_demo.py | Demo |

The knowledge/ notes are sample training notes, not official NICE documentation.
