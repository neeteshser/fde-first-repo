# CXone Implementation Assistant – Low-Level Design

## 1. API (FastAPI)

| Method | Path | Who | What it does |
|---|---|---|---|
| POST | /plans | engineer | Submit requirements → starts the workflow, returns `plan_id` |
| GET | /plans/{id} | engineer, architect | Status, current step, plan, citations |
| GET | /plans/{id}/events | engineer | Live progress (server-sent events) |
| POST | /plans/{id}/decision | architect | Approve / edit / reject, with comment |
| GET | /plans?status= | project lead | List plans by status |
| GET | /health, /ready | platform | Liveness and readiness |

Request:
```json
POST /plans
{ "customer": "Acme Bank", "tenant_id": "acme-prod",
  "requirements": "English + Spanish IVR, balance lookup, callback when wait > 5 min ..." }
```
Rules: requirements 20–8000 chars, unknown fields rejected (422), request ID on every
response, 10 plans/min per user.

## 2. Data structures (Pydantic)

```python
class Spec(BaseModel):                     # Requirements Analyst output
    channels: list[Literal["voice", "chat", "email", "sms"]]
    languages: list[str]
    queues: list[str]
    routing_rules: list[str]
    integrations: list[str]                # e.g. "core banking API"
    compliance: list[str]                  # e.g. "PCI", "call recording"
    open_questions: list[str]

class Step(BaseModel):
    title: str
    cxone_feature: str                     # e.g. "Studio script", "ACD skill", "Callback"
    details: str
    citations: list[str]                   # doc id + section; must not be empty

class Plan(BaseModel):                     # Solution Designer output
    summary: str
    steps: list[Step]
    risks: list[str]
    unsupported: list[str]                 # needs that CXone can't do out of the box

class Validation(BaseModel):               # Validator output
    passed: bool
    problems: list[str]

class Decision(BaseModel):
    action: Literal["approve", "edit", "reject"]
    comment: str = ""
    edited_plan: Plan | None = None
```

Database (Postgres):

| Table | Key columns |
|---|---|
| plans | id, customer, tenant_id, status, spec_json, plan_json, created_by, created_at |
| decisions | id, plan_id, action, comment, decided_by, decided_at |
| audit_log | id, plan_id, request_id, event, actor, at |
| documents | id, source, title, version, indexed_at |

Status: `queued → analysing → retrieving → designing → validating → awaiting_approval → approved | rejected | failed`

## 3. Agents

| Agent | Input | Output | LLM? | Notes |
|---|---|---|---|---|
| Requirements Analyst | requirements text | Spec | yes, temperature 0 | Structured output; open questions if unclear |
| Knowledge Retriever | Spec | top chunks + tenant config | no | Hybrid search, top 8 per topic; MCP read tools |
| Solution Designer | Spec + chunks + config | Plan | yes | Must cite a chunk for every step |
| Validator | Plan + chunks | Validation | rules first, LLM second | Rules: schema, citations exist, no empty steps. LLM: is each step supported by its source? |

## 4. MCP tools (CXone, read-only in v1)

| Tool | Input | Returns |
|---|---|---|
| list_skills | tenant_id | skills: id, name, media type |
| list_teams | tenant_id | teams and agent counts |
| get_ivr_scripts | tenant_id | script names, last modified |
| get_routing_config | tenant_id, queue | routing rules for a queue |
| search_docs | query, k | doc chunks with ids (wraps RAG) |

Rules: tool allowlist per agent (only the Retriever can call CXone tools), arguments
validated by schema, tenant must match the plan's tenant, CXone token fetched from the
vault by the MCP server only, every call logged with the request ID.

## 5. Workflow (LangGraph)

![Workflow diagram](diagrams/workflow.png)

Mermaid source (renders on GitHub):

```mermaid
stateDiagram-v2
    [*] --> analyse
    analyse --> retrieve
    retrieve --> design
    design --> validate
    validate --> approval: passed
    validate --> design: failed, retries < 1
    validate --> fallback: failed again
    fallback --> approval
    approval --> [*]: approve / reject
    approval --> design: edit requested
```

State:
```python
class State(TypedDict):
    plan_id: str
    request_id: str
    requirements: str
    spec: Spec | None
    chunks: list[dict]
    tenant_config: dict
    plan: Plan | None
    validation: Validation | None
    retries: int
    errors: list[dict]
    status: str
```

- **Checkpoints** saved to Redis after every node, so a crash resumes where it stopped.
- **Approval** uses LangGraph `interrupt`: the run pauses until POST /decision arrives.
- **Fallback**: if validation fails twice, return the retrieved docs grouped by topic with
  "needs manual design" (no LLM), so the engineer still gets something useful.

## 6. Reliability per call

| Call | Timeout | Retries | On failure |
|---|---|---|---|
| LLM | 30 s | 3, backoff 1/2/4 s, honour retry-after | fallback node |
| Vector search | 5 s | 1 | keyword search only |
| CXone API (MCP) | 10 s | 2 | continue without tenant config, flag it in the plan |
| Postgres | 3 s | 2 | fail the request (500, generic message) |

Cache: same requirements text + same doc version → reuse the plan (24 h), only successes cached.