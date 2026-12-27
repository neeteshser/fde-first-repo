# Day 26 – System Design Notes: CXone Implementation Assistant

## What I designed
An internal tool that takes a customer's business requirements (for example "English +
Spanish IVR, callback when wait > 5 min, VIPs to senior agents"), finds the right CXone
docs, and drafts an implementation plan. An architect approves the plan before anyone
uses it.

I didn't build it today. I wrote the design, using parts I've already built and tested
on days 11–25.

## How it works
1. The engineer submits requirements. The API checks login and role, and guardrails mask PII.
2. The Analyst (small model) turns the text into a structured spec.
3. The Retriever searches the docs and reads the tenant's current config through MCP
   (read-only). Both run at the same time.
4. The Designer (big model) writes the plan. Every step must cite a source.
5. The Validator checks it: code rules first, then an LLM judge. One retry if it fails,
   then a fallback.
6. The plan waits for human approval. Approve, edit or reject all go in the audit log.

Diagrams: `diagrams/hld.png`, `diagrams/workflow.png`, `diagrams/sequence.png`.

## Key numbers
| | |
|---|---|
| Latency | ~12 s typical, ~28 s p95 (target < 30 s) |
| Tokens per plan | ~14.5k in, ~4.5k out |
| LLM cost | ~$0.006 per plan, ~$28/month at 200 plans/day |
| Total cost | ~$280–540/month, so ~$0.06–0.12 per plan |
| Threats covered | 11, each with more than one control |

## What I learned
- Writing the requirements first made everything else easier. The 30 s target shaped
  the latency design and 200 plans/day shaped the cost estimate.
- LLM tokens were the cheap part. Servers cost about 10× more than the model calls.
- The Designer's output length drives most of the wait. Writing fewer tokens helps more
  than faster search.
- For a tool that touches live contact centres, I chose safety over autonomy:
  a fixed workflow, read-only tools and a human always approves.
- Every speed or cost saving had a price. Writing down "what it costs us" and
  "revisit when" for each decision made the trade-offs clear.

## Files
| File | What's in it |
|---|---|
| REQUIREMENTS.md | Users, 8 functional requirements, quality targets, scope |
| HLD.md | Architecture diagram, components, data flow, deployment |
| LLD.md | API, data models, agents, MCP tools, workflow, reliability per call |
| SEQUENCE.md | End-to-end sequence diagram + what happens on failure |
| THREAT_MODEL.md | Assets, trust boundaries, 11 threats and controls |
| COST_LATENCY.md | Token and cost estimate, latency budget, optimisations |
| TRADEOFFS.md | 12 decisions with alternatives, costs and when to revisit |

## Open points
- Confirm which LLM provider is approved for customer data.
- Check Groq's current prices (they changed in Dec 2026).
- Get a read-only CXone API user per customer tenant.
