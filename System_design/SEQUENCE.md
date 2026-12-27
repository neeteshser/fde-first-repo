# CXone Implementation Assistant – Sequence Diagram

One request from submission to approval (happy path, with the validation retry).

![Sequence diagram](diagrams/sequence.png)

Mermaid source (renders on GitHub):

```mermaid
sequenceDiagram
    autonumber
    actor E as Engineer
    participant API as API service
    participant G as Guardrails
    participant O as Orchestrator
    participant LLM as LLM gateway
    participant RAG as RAG search
    participant MCP as MCP server
    participant CX as CXone APIs
    participant DB as Postgres
    actor A as Architect

    E->>API: POST /plans (requirements)
    API->>API: check SSO + role, rate limit, assign request ID
    API->>G: check input
    G-->>API: PII masked, no injection
    API->>DB: save plan (status queued)
    API-->>E: 202 Accepted + plan_id
    API->>O: start workflow
    E->>API: GET /plans/{id}/events
    API-->>E: progress stream

    O->>LLM: Analyst: requirements to Spec
    LLM-->>O: Spec (schema checked)

    par knowledge
        O->>RAG: search topics from Spec
        RAG-->>O: top chunks with doc ids
    and tenant config
        O->>MCP: list_skills, get_routing_config
        MCP->>MCP: allowlist + schema + tenant check, token from vault
        MCP->>CX: read-only API calls
        CX-->>MCP: current config
        MCP-->>O: config
    end

    O->>LLM: Designer: Spec + chunks + config to Plan
    LLM-->>O: Plan with citations

    O->>O: Validator rules: schema, citations exist
    O->>LLM: Validator judge: is each step supported?
    LLM-->>O: Validation

    alt validation failed
        O->>LLM: Designer retry with problems listed
        LLM-->>O: new Plan
    end

    O->>G: check output
    G-->>O: no secrets or PII in plan
    O->>DB: save plan (awaiting_approval)
    O-->>A: notify: plan ready for review
    Note over O: workflow paused (interrupt)

    A->>API: POST /plans/{id}/decision (approve)
    API->>DB: save decision + audit log
    API->>O: resume
    O->>DB: status approved
    API-->>E: plan approved
```

## What happens when things go wrong
| Where | Problem | What the system does |
|---|---|---|
| Step 3 | Prompt injection found | 400, nothing reaches the LLM, logged |
| Steps 10–11 | LLM rate limit / timeout | Retry with backoff; after 3 tries, fail the plan with a clear status |
| Steps 14–18 | CXone API down | Continue without tenant config; plan says "tenant config not checked" |
| Steps 22–25 | Fails validation twice | Fallback: retrieved docs grouped by topic, marked "needs manual design" |
| Step 26 | Secret or PII in output | Blocked and masked before saving |
| Step 30 | Architect rejects | Status rejected, comment saved; engineer can resubmit |