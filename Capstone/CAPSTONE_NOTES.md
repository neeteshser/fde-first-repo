# Capstone notes: CXone Implementation Assistant

## What I built

A small working app. You paste a customer's CXone requirement, and it gives back an implementation plan. Each step cites the note it came from. It also lists risks and the checklists that apply. It puts together the pieces from earlier days: RAG, LangGraph, MCP, FastAPI, reliability, tests and CI-style lint.

```
Browser UI / curl
      │
FastAPI (api.py)  ── request id, error format, sessions
      │
LangGraph (graph.py)
  analyse → retrieve → draft → validate → finalize
              │
        MCP client ──stdio──> MCP server (mcp_server.py)
                                ├ search_documents  (hybrid RAG over knowledge/)
                                └ get_checklist     (knowledge/checklists.json)
```

## How to run it

```bash
cd Capstone
source .venv/bin/activate          # Python 3.12 venv, lives in ~/venvs/capstone
uvicorn api:app --port 8010
# UI:   http://localhost:8010/
# docs: http://localhost:8010/docs   (dev only)
python -m pytest -q                # 34 tests
python run_demo.py                 # writes DEMO_RESULTS.md
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | /health | is the process alive |
| GET | /ready | MCP connected, tools, active sessions |
| POST | /v1/plans | requirement in, plan out (send session_id for a follow-up) |
| GET | /v1/sessions/{id} | turns so far in a session |
| DELETE | /v1/sessions/{id} | end a session |
| GET | / | the UI |

Every error has the same shape: `{"error": {"code", "message", "request_id"}}`.

- 422 `invalid_input`: requirement too short or too long, an unknown field, or a bad session id
- 404 `session_not_found`: the session expired, was deleted, or the server restarted
- 400 `simulate_not_allowed`: fault injection was sent in prod
- 500 for anything else, with no stack trace sent to the client

## How each part works

- **RAG:** the knowledge notes are split into one chunk per `##` section (23 chunks). The search score is 0.7 vector + 0.3 keyword. Anything under 0.25 is dropped, so off-topic questions return nothing instead of junk. If the vector search fails, it falls back to keyword only.
- **MCP:** the vector model (torch) loads only in the MCP server process. The API itself stays small, about 100 MB instead of about 1 GB. The client keeps one open session and wraps every call in a timeout and retry. Bad arguments are not retried. If the server is down, the call fails straight away.
- **Workflow:**
  - The analyst turns free text into a structured spec.
  - Retrieve runs up to 6 searches and pulls the checklists.
  - The drafter writes steps using only the sources.
  - Validate checks that every citation is a real retrieved id and gives the drafter one more try.
  - Each result ends with one status: complete, needs_review, fallback or out_of_scope.
- **Sessions:** LangGraph MemorySaver, with the thread id set to the session id. A follow-up merges with the previous requirement. Sessions live in memory with a 60-minute TTL and a cap of 200. A restart loses them, which is why you get a 404 for an old id.
- **When things break:** if MCP is down, it uses local keyword search and adds a warning. If the LLM is down or rate limited, it returns a fallback plan built from the sources and checklists, so the user still gets something useful and clearly marked.

## Tests

34 pass in about 15 s. The LLM is faked in the tests, so they don't need a key or network. MCP is real.

- RAG: keyword search, plus the vector-fail fallback
- MCP: both tools, 5 searches, off-topic, no retry on bad args, fail fast when down
- Workflow: complete, follow-up, out of scope, bad citation redraft, LLM down, MCP down
- API: contract shape, five 422 cases, 404, session flow, simulate blocked in prod, generic 500

Lint uses the same ruff rules as CI (`ruff.toml`) and passes.

## Demo results (real Groq calls)

| # | Scenario | Result |
|---|---|---|
| S1 | Bank: bilingual IVR, callback, VIP, PCI | complete, 4.4 s |
| S2 | Follow-up: add web chat (same session) | complete, turn 2 |
| S3 | Retail: holiday peak, go-live | fallback: the Groq rate limit was hit during draft |
| S4 | Insurance: CRM screen pop | complete |
| S5 | Write me a poem | out_of_scope |
| S6 | Simulated LLM quota error | fallback in 0.01 s |
| S7 | "short" | 422 invalid_input |

S3 wasn't planned as a failure. The free Groq tier (about 8k tokens a minute) ran out mid-demo. The app did what it should: it retried, then gave a fallback plan with a warning instead of crashing. In an earlier run the same scenario completed after the retries worked.

## What I learned

- Keep heavy things (torch) in one process, behind a tool boundary. The API starts fast and stays light.
- A lazy-loaded model needs a lock, and it has to load *before* the timeout starts. Otherwise retries race each other and every search hangs. I hit this bug and fixed it.
- Don't retry errors that will never succeed (bad args), and don't wait on a server that's down.
- One error format and a request id on everything makes debugging much easier.
- Don't put a venv in an iCloud-synced folder. Installing torch there nearly froze my 8 GB Mac. I moved it to `~/venvs/capstone` and symlinked it.
- Always check which venv is active. Most of my "test failing" moments came from running the wrong Python.

## What I'd do next

- Move sessions to Redis so they survive a restart and work with more than one worker.
- Add auth on `/v1/*` and a paid LLM tier, or a queue for rate limits.
- Replace the sample notes in `knowledge/` with real, approved documentation.
- Add a Dockerfile and a CI job for Capstone, the same as Day 24–25.
