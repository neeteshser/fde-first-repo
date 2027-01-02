# Architecture: CXone Implementation Assistant

![High-level design](../System_design/diagrams/hld.png)

*This Day 26 diagram is the target production design (SSO, Postgres, Redis, Langfuse, human approval).
What's built today is the subset below; the deck (slide 4) shows the as-built version.*

## One request, end to end

1. **UI / API (FastAPI).** The browser posts the requirement to `POST /v1/plans`. The API checks the input
   (length, no extra fields) and gives the request an id.
2. **Guard (guard.py).** Before any LLM call: card numbers, emails and phones are removed, and prompt
   injection is blocked. Customer text is wrapped in `<customer_input>` tags so the model treats it as data.
3. **Workflow (LangGraph).** Five nodes:
   - **analyse**: the LLM turns free text into a spec (in scope?, channels, languages, search queries, checklist topics).
   - **retrieve**: calls the MCP tools to get matching doc sections and checklists.
   - **draft**: the LLM writes ordered steps, each citing a source id.
   - **validate**: plain code, no LLM. Every step must cite a real retrieved source, and there must be at least 2 steps.
     If not, it goes back to draft once (max 2 drafts).
   - **finalize**: sets the status (`complete`, `needs_review`, `out_of_scope`, `fallback`) and the warnings.
4. **MCP server (stdio).** Two read-only tools: `search_documents` and `get_checklist`. If MCP is down, the
   same search runs in-process, so the plan still works.
5. **RAG (rag.py).** Hybrid search over 23 sections of CXone docs: 0.7 vector + 0.3 keyword, min score 0.25.
6. **LLM (Groq, gpt-oss-20b).** Called with retry, timeouts and a 1-hour cache (reliability.py). If the LLM is
   down or out of quota, finalize returns a `fallback` plan built from keyword search and checklists.
7. **Sessions (MemorySaver).** Each session id keeps its history, so follow-ups update the same plan.

![Workflow](../System_design/diagrams/workflow.png)

## Why I built it this way

| Choice | Why |
|---|---|
| LangGraph, not one big prompt | Each step is small and testable, and the validate → redraft loop is explicit. |
| Rule-based validation | Citations are checked by code, so a made-up source can't get through. |
| MCP for the tools | Docs and checklists are behind a standard interface that other agents could reuse. |
| Hybrid search | Vectors catch meaning ("call back later"), keywords catch exact terms ("PCI"). |
| Fallbacks everywhere | A free-tier LLM hits rate limits. The user still gets something useful, marked as such. |

More detail: [System_design/](../System_design/) (HLD, sequence diagram, trade-offs, threat model).
