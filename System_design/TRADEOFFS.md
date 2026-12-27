# CXone Implementation Assistant – Architecture Trade-offs

Each decision: what we chose, what we gave up, and when we'd change our mind.

| # | Decision | Chosen | Alternative | Why | What it costs us | Revisit when |
|---|---|---|---|---|---|---|
| D1 | Workflow style | Fixed LangGraph graph (analyse → retrieve → design → validate) | Free-form autonomous agent that picks its own tools | Predictable, testable, easy to pause for approval, bounded cost | Less flexible for odd requests | Requests vary a lot and the fixed path keeps failing |
| D2 | Models | 20b for Analyst/Validator, 120b for Designer | One big model for everything | Cheaper and faster where the task is simple | Two models to test and monitor | Price or quality gap between models changes |
| D3 | Retrieval | Hybrid search (vector + keyword), top 8 chunks | Vector only / long-context "send all docs" | Keyword catches exact CXone terms; small context is cheap and fast | Two indexes to maintain | Long-context prices drop a lot |
| D4 | Vector store | pgvector in Postgres | Dedicated vector DB | One database to run, backup and secure | Slower at very large scale | Index grows past a few million chunks |
| D5 | Tenant access | Read-only MCP tools in v1 | Let the assistant apply config | Can't break a live contact centre | Engineers still apply changes by hand | Plans are reliably accepted; then add writes behind approval |
| D6 | Human approval | Required for every plan | Auto-approve when the Validator passes | Validator can be wrong; customer impact is high | Slower; needs architect time | Approval rate is very high and errors are rare |
| D7 | Validation | Rules first, then LLM judge, 1 retry | No validation / many retries | Catches most errors cheaply; retries are capped | ~25% of plans take ~8 s longer | Retry rate stays high: fix the Designer prompt instead |
| D8 | Response style | Async: 202 + progress stream | One blocking HTTP call | 30 s is too long for one request; streaming feels fast | More complex API and UI | – |
| D9 | Failure handling | Deterministic fallback (grouped docs, "needs manual design") | Fail with an error | Engineer always gets something useful | Fallback output is less polished | – |
| D10 | Hosting | Containers on a managed platform, managed DB and Redis | Serverless functions / VMs | Long-running workflows and loaded models suit containers; CI already builds images | Pay for idle capacity | Volume becomes very spiky |
| D11 | LLM provider | Fast hosted open models (Groq) behind a gateway | Self-hosted models | No GPUs to run; fast tokens help latency | Customer data leaves our network (masked) | Policy needs data to stay in-house |
| D12 | Dependency risk | Block merges on pip-audit; documented exceptions | Warn only | Known CVEs never reach main | Upgrades sometimes forced at bad times | – |

## Overall balance
| Quality | Where we landed |
|---|---|
| Accuracy | High priority: citations, validation, human approval |
| Security | High priority: read-only tools, layered guards, vault, audit |
| Latency | Good enough (< 30 s p95), helped by streaming and parallel steps |
| Cost | Low: ~$0.06–0.12 per plan; infrastructure is most of it |
| Scalability | Fine for 50 users / 200 plans a day; queue and workers are the next step |
| Complexity | Kept moderate: one workflow, one database, reused tested parts |

## What v2 could add
- Write actions to CXone through MCP, each one approved by a human.
- Learning from approved and edited plans (feedback into retrieval and prompts).
- Queue + worker pool for larger teams.