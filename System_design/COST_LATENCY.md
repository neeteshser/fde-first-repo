# CXone Implementation Assistant – Cost and Latency

## Part 1: Cost

### Usage assumptions
| Item | Assumption |
|---|---|
| Users | 50 engineers |
| Volume | 200 plans/day × 22 working days = 4,400 plans/month |
| LLM calls per plan | 3 (Analyst, Designer, Validator) + Designer retry in 25% of plans |
| Embeddings | Local model (all-MiniLM-L6-v2), no API cost |
| Prices (Groq, Dec 2026, check groq.com/pricing) | gpt-oss-20b: $0.17 in / $0.36 out per 1M tokens; gpt-oss-120b: $0.33 in / $0.71 out |

### Tokens per plan
| Call | Model | Input tokens | Output tokens (incl. reasoning) | Why |
|---|---|---|---|---|
| Analyst | 20b | 1,500 | 800 | System prompt + requirements |
| Designer | 120b | 6,000 | 2,500 | Spec + 8 doc chunks (~500 each) + tenant config |
| Validator judge | 20b | 5,500 | 600 | Plan + the chunks it cites |
| Designer retry (25%) | 120b | +1,500 avg | +625 avg | 25% × one more Designer call |
| **Total** | | **~14,500** | **~4,500** | |

### LLM cost
| | Per plan | Per month (4,400 plans) |
|---|---|---|
| Mixed models (20b + 120b), as designed | ~$0.0064 | ~$28 |
| 120b for every call | ~$0.0080 | ~$35 |
| 10× safety margin (longer docs, more retries) | ~$0.064 | ~$280 |

### Infrastructure (monthly, rough ranges)
| Item | Size | Cost |
|---|---|---|
| Containers: API ×2, orchestrator ×2, MCP ×1 | 2 vCPU / 4 GB each | $150–250 |
| Postgres (managed, with pgvector for vectors) | small | $50–100 |
| Redis (managed) | small | $30–50 |
| Observability (Langfuse) | self-hosted or starter plan | $0–60 |
| Secrets vault, logs, backups | | $20–50 |
| **Total infrastructure** | | **$250–510** |

### Total
- **~$280–540 per month**, or **about $0.06–0.12 per plan** all-in.
- LLM tokens are under 10% of the cost; **infrastructure is the main cost**.
- Compare: one engineer-day saved per plan is worth far more than $0.12.

### How we keep cost down
- Small model (20b) for extraction and checking; big model (120b) only for writing the plan.
- Cache: same requirements + same doc version → reuse the plan; tenant config cached 15 min.
- Prompt caching: fixed system prompt first, so the provider bills repeated prefixes at a discount.
- Send top 8 chunks, not whole documents; cap output with max_tokens.
- Rule checks before the LLM judge: if rules fail, skip the judge call.
- Token budget per plan (e.g. 30k); stop and flag if exceeded.
- Track cost per plan in Langfuse; alert if the daily spend doubles.

### Limits to plan for
- Free tier is not enough: ~1,000 LLM calls/day and peaks of 20 plans at once
  (~400k tokens in 30 s) need a paid tier with higher tokens-per-minute limits.


## Part 2: Latency

### Target
Plan ready in < 30 s (p95). Progress shown from the first second.

### Where the time goes (one plan)
| Stage | Typical | Slow case (p95) | Notes |
|---|---|---|---|
| API: auth, guard, save | 0.2 s | 0.5 s | Regex guard; an LLM-based guard would add ~1 s |
| Analyst (20b) | 2 s | 4 s | ~800 output tokens |
| Retrieval + tenant config (in parallel) | 1.5 s | 4 s | Vector search ~0.3 s; CXone API calls 1–3 s; time = the slower one |
| Designer (120b) | 6 s | 10 s | ~2,500 output tokens: **biggest single cost** |
| Validator: rules + judge (20b) | 1.5 s | 3 s | Rules take ms; the judge is one short LLM call |
| Designer retry (25% of plans) | – | 8 s | Only when validation fails |
| Output guard + save | 0.2 s | 0.5 s | |
| **Total** | **~12 s** | **~28 s** | Within the 30 s target, but close at p95 |

### Bottlenecks
1. **LLM output tokens:** speed is set by how many tokens the model writes; the Designer writes the most.
2. **Sequential calls:** Analyst → Designer → Validator must wait for each other.
3. **Retries:** a failed validation adds a whole Designer call; a 429 adds the retry-after wait.
4. **CXone API:** outside our control; slow tenants slow everyone.
5. **Cold start:** the first request after a restart loads the embedding model
   (measured on Day 24: 37.8 s cold vs 3.05 s after adding a warm-up).

### Optimisations
| Optimisation | Saves | Cost of doing it |
|---|---|---|
| Stream progress over SSE; return 202 straight away | Feels instant | Small: events endpoint |
| Retrieval and CXone config in parallel | 1–3 s | Small |
| Warm-up at startup + readiness check | Removes the 30 s+ cold start | Done on Day 24 |
| Cache plans (24 h) and tenant config (15 min) | Whole plan on a hit | Cache invalidation when docs change |
| 20b for Analyst and Validator; low reasoning effort | 1–3 s | Slightly lower quality on edge cases |
| Short JSON output, max_tokens cap | 1–3 s | Must keep plans complete |
| Better Designer prompt → fewer retries | 8 s on 25% of plans | Prompt work + evals |
| Timeouts on every call (LLM 30 s, CXone 10 s) | Caps the worst case | Need fallbacks (in the LLD) |
| Queue + workers for peaks | Keeps the API fast under load | More moving parts |

### How we measure it
- Langfuse trace per plan with time per node (analyse, retrieve, design, validate).
- Dashboard: p50 / p95 per stage, retry rate, cache hit rate, 429 count.
- Alert if p95 > 30 s for 15 minutes.