# CXone Implementation Assistant – High-Level Design

## Architecture

![HLD diagram](diagrams/hld.png)

Mermaid source (renders on GitHub):

```mermaid
flowchart LR
    U["Engineer<br/>(Web UI, SSO)"] --> API["API service<br/>FastAPI"]
    API --> G["Guardrails<br/>input + output"]
    G --> O["Orchestrator<br/>LangGraph workflow"]

    subgraph Agents
        A1["Requirements Analyst"]
        A2["Knowledge Retriever"]
        A3["Solution Designer"]
        A4["Validator"]
    end
    O --> A1 & A2 & A3 & A4

    A1 & A3 & A4 --> LLM["LLM gateway<br/>cache, retry, timeout"]
    LLM --> P["LLM provider"]

    A2 --> RAG["RAG search<br/>vector + keyword"]
    RAG --> VDB[("Vector DB")]
    ING["Ingestion pipeline<br/>chunk + embed"] --> VDB
    KS["CXone docs<br/>runbooks<br/>past projects"] --> ING

    A2 --> MCP["MCP server<br/>CXone tools, read-only"]
    MCP --> CX["CXone APIs<br/>customer tenant"]
    MCP -.token.-> V["Secrets vault"]

    O --> H["Human approval<br/>approve / edit / reject"]
    H --> U
    O --> DB[("Postgres<br/>requests, plans, audit")]
    O --> R[("Redis<br/>cache, rate limit, checkpoints")]
    API & O & MCP -.traces.-> OBS["Observability<br/>Langfuse + logs"]
```

## Components

| Component | Job | Built on (earlier day) |
|---|---|---|
| Web UI | Submit requirements, watch progress, approve plans | – |
| API service | Auth (SSO), roles, request ID, rate limit, input limits | api_engineering, Docker_packaging |
| Guardrails | Block prompt injection, mask PII going in, check output going out | Guardrails, Security |
| Orchestrator | Runs the agent workflow, pauses for approval, resumes | LangGraph_basics, Orchestration |
| Requirements Analyst | Turns free text into a structured spec | Multi_agent |
| Knowledge Retriever | Finds CXone docs, runbooks and current tenant config | RAG_pipeline, MCP_server |
| Solution Designer | Writes the plan, each step mapped to a CXone feature and cited | Multi_agent |
| Validator | Checks format, citations and unsupported features; sends it back if weak | Evaluation |
| LLM gateway | One place for model calls: cache, retry, timeout, token count | Reliability, LLM_connector |
| RAG search + ingestion | Hybrid search over indexed knowledge | Document_ingestion, Embeddings_vector_search |
| MCP server | CXone API tools, read-only in v1, credentials from vault | MCP_fundamentals, MCP_server |
| Human approval | Engineer approves, edits or rejects; nothing is final without it | Human_approval |
| Postgres | Requests, plans, approvals, audit trail | – |
| Redis | LLM cache, rate limits, workflow checkpoints | Reliability |
| Observability | Traces per request, cost per request, errors | Observability |

## Data flow (happy path)
1. Engineer submits requirements in the UI; API checks login and role, assigns a request ID.
2. Guardrails mask PII and block injection attempts.
3. Analyst extracts a structured spec (channels, queues, routing, integrations, compliance).
4. Retriever searches the knowledge base and, if allowed, reads the tenant's current config through MCP.
5. Designer writes the plan with citations.
6. Validator checks it; if it fails, the Designer gets one retry with the problems listed.
7. The plan is saved and the workflow pauses for human approval.
8. Engineer approves, edits or rejects; the decision goes to the audit trail.

## Deployment
- Each service is a Docker image, built and tested by CI (lint, tests, audit, smoke test).
- Runs on a container platform (Kubernetes or a managed container service), 2+ replicas of the API and orchestrator.
- Vector DB, Postgres and Redis are managed services.
- Secrets in a vault; nothing in images or prompts.