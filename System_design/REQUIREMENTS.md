# CXone Implementation Assistant – Requirements

## Problem
Turning a customer's business requirements into a CXone setup takes an engineer days:
reading the request, searching docs, mapping needs to CXone features, writing the plan.
The assistant drafts that plan in minutes. An engineer reviews and approves it.

## Users
| User | What they want |
|---|---|
| Implementation engineer | A first-draft plan with steps and doc links |
| Solution architect | Check the design, spot gaps and risks early |
| Project lead | See status: drafted, approved, rejected |

## Example input
"Bank wants an English + Spanish IVR, balance lookup through their core banking API,
callback when wait > 5 min, VIP customers go to senior agents, calls recorded for PCI."

## Functional requirements
| ID | The system must |
|---|---|
| FR1 | Accept requirements as text or an uploaded document |
| FR2 | Extract a structured spec: channels, languages, queues, routing rules, integrations, compliance |
| FR3 | Retrieve CXone knowledge (product docs, internal runbooks, past projects) with citations |
| FR4 | Generate an implementation plan mapped to CXone features (Studio scripts, skills, ACD routing, IVR, callback, integrations) |
| FR5 | Validate the plan: valid format, every step cited, unsupported features flagged |
| FR6 | Send the plan for human approval: approve, edit or reject with comments |
| FR7 | Read current tenant config through CXone APIs (read-only, via MCP tools) |
| FR8 | Keep an audit trail: who asked, what was generated, who approved |

## Quality targets (non-functional)
| Area | Target |
|---|---|
| Latency | Plan ready in < 30 s (p95); progress shown while it works |
| Accuracy | Every recommendation cites a source; groundedness score ≥ 0.8 in evals |
| Security | SSO login, roles, customer PII masked before the LLM, CXone credentials never in prompts |
| Reliability | Retries, timeouts, fallback answer; 99.5% uptime in business hours |
| Cost | Measured per plan; target set in COST_LATENCY.md |
| Scale | 50 engineers, ~200 plans/day, peaks of 20 at once |
| Observability | Every request traced end to end with one request ID |

## Out of scope (v1)
- Writing config to a live CXone tenant (read-only in v1; writes come later, behind approval)
- Voice or chat interface for end customers (internal tool only)
- Pricing or licence quotes

## Assumptions and open questions
- CXone docs and runbooks can be indexed (licence and access confirmed?)
- Which LLM provider is approved for customer data?
- Read-only API user available per customer tenant?