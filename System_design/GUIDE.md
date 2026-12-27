# Day 26 – System Design: CXone Implementation Assistant

Goal: design (not build) an AI assistant that reads a customer's business requirements,
looks up CXone knowledge, and writes an implementation plan that a human approves.

It reuses what I built on days 11–25: RAG, LangGraph agents, MCP tools, guardrails,
human approval, reliability, Docker and CI.

## Files

| File | Step | What's in it |
|---|---|---|
| REQUIREMENTS.md | 1 | Users, what it must do, quality targets, scope |
| HLD.md | 2 | Architecture diagram, components, data flow |
| LLD.md | 3 | APIs, agents, data structures, tools, workflow logic |
| SEQUENCE.md | 4 | End-to-end sequence diagram |
| THREAT_MODEL.md | 5 | Risks and controls |
| COST_LATENCY.md | 6–7 | Token and cost estimate, latency budget, optimisations |
| TRADEOFFS.md | 8 | Design decisions and why |

Diagrams are Mermaid: they render on GitHub and in the Cursor markdown preview.

## Steps

1. Requirements: who uses it, what it does, targets
2. HLD: boxes and arrows for the whole system
3. LLD: each part in detail
4. Sequence diagram: one request from start to approval
5. Threat model: what can go wrong, how we stop it
6. Cost: tokens per request, cost per month
7. Latency: where time goes, how to cut it
8. Trade-offs: choices made and what they cost
