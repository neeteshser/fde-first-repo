# Quality and metrics

Measured numbers first, then estimates. Each one says where it comes from.

## Testing (measured)

| What | Result | Evidence |
|---|---|---|
| Automated tests | **65 passing**, lint clean | `Validation/evidence/regression_after.txt` |
| Before the Day 28 fixes | 54 passed, 10 failed | `Validation/evidence/regression_before.txt` |
| Test types | API 11, functional 7, MCP 10, negative 11, RAG 4, security 13, workflow 9 | `Capstone/tests/` |
| CI on every push | lint, tests, dependency audit, docker build | `.github/workflows/ci.yml` |
| Live acceptance (11 scenarios) | **7/11 pass** (was 5/11 before fixes) | `Validation/ACCEPTANCE_RESULTS.md` |
| Safety scenarios | 5/5 pass: direct + indirect injection, sensitive data, LLM down, bad input | AC-07…AC-11 |
| Invented citations | **0**: every cited source was a real retrieved doc | validate node + acceptance run |
| Defects | 11 found, 8 fixed (both criticals), 3 open | `Validation/DEFECTS.md` |

## Speed (measured, 17 live plans, Groq free tier)

| Median | p90 | Max | Under 10 s |
|---|---|---|---|
| **15.7 s** | 33.7 s | 39.6 s | 6 of 17 |

The slow runs were waits for the free-tier rate limit (about 8k tokens a minute), not processing time.
A repeated request is served from the cache in under a second.

## Reliability (tested)

- LLM down or out of quota → `fallback` plan from keyword search and checklists (AC-10, tests).
- MCP server down → same search runs in-process (tests).
- Retry with backoff and timeouts on every LLM call; faults injected in tests to prove it.

## Cost (estimate, not measured)

From `System_design/COST_LATENCY.md`, assuming 200 plans a day on paid models:
- LLM: about **$0.0064 per plan** (about $28 a month).
- All-in with hosting and monitoring: about **$280–540 a month**, or $0.06–0.12 per plan.
- Target p95 under 30 s needs a paid tier: the free tier's p90 is 33.7 s.
