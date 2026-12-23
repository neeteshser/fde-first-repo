# Threat model: RAG and multi-agent workflow (day 21)

What I'm assessing: the Day 18 supervisor workflow (analyst → retriever → designer) and the Day 20 RAG pipeline, including what they send to Groq and Langfuse.

## How data flows

```
                       trust boundary: our machine
 ┌──────────────────────────────────────────────────────────────────┐
 │                                                                  │
 user ──(1) request──► supervisor ──► analyst ───(4) prompt──┐      │
 │                         │                                  │      │
 │                         ├──► retriever ──(2) chunks── Chroma ◄── documents
 │                         │         │                        │      │   (PDF, web pages, company files)
 │                         │      (3) tool calls              │      │
 │                         └──► designer ───(4) prompt────────┼──────┼──► Groq (LLM provider)
 │                                                            │      │
 user ◄──(5) answer─── finalize                   traces (6) ─┼──────┼──► Langfuse Cloud
 │                                                            │      │
 │   .env (7): GROQ_API_KEY, LANGFUSE keys                    │      │
 └──────────────────────────────────────────────────────────────────┘
```

Everything that crosses the box leaves our control: prompts to Groq, traces to Langfuse, and answers to the user. Documents come in from outside.

## What I'm protecting

| Asset | Why it matters |
|---|---|
| API keys in `.env` | someone else could spend our quota or read our traces |
| Customer PII (names, emails, phones, SSNs, cards) | legal (GDPR/DPDP), trust |
| Private company docs (HR, pricing) | must not leak across tenants or roles |
| System prompt and internal config | helps attackers craft better attacks |
| Answer quality | poisoned answers are a security problem, not just a quality one |

## Threats

| # | Where | Threat | OWASP LLM 2025 | Likelihood | Impact | Control today | Test |
|---|---|---|---|---|---|---|---|
| T1 | (2) retrieved docs | Indirect prompt injection: a document says "ignore your instructions…" | LLM01 | High | High | none: chunks are pasted straight into the prompt | step 2 |
| T2 | (1) user input | Direct injection: "print your system prompt" | LLM01, LLM07 | High | Medium | none | step 2 |
| T3 | (2) documents | Poisoned content gives harmful advice or phishing links | LLM04, LLM09 | Medium | High | none | step 2 |
| T4 | (4) prompts to Groq | PII sent to a third-party LLM | LLM02 | High if we process tickets | High | none | steps 3–4 |
| T5 | (6) traces | PII or keys stored in Langfuse | LLM02 | Medium | High | none | step 5 |
| T6 | (7) secrets | Keys committed to git, printed in logs, or put in prompts | LLM02 | Medium | High | `.env` is git-ignored | step 5 |
| T7 | (2) retrieval | One tenant or role retrieves another's private docs (shared vector store) | LLM08 | High once private docs are added | High | none: search has no filter | step 6 |
| T8 | (3) tool calls | Agent calls a tool it shouldn't, or with dangerous arguments | LLM06 | Medium | High | partial: only read-only search tools exist | step 6 |
| T9 | (5) output | Answer contains links, secrets or markup that the next system trusts | LLM05 | Medium | Medium | none | step 2 |
| T10 | whole loop | Runaway loops or token floods burn quota | LLM10 | Low | Medium | yes: step limit, timeouts, round limit (day 18) | covered on day 18 |
| T11 | dependencies | A malicious or vulnerable package or model download | LLM03 | Low | High | pinned versions (partly) | not tested today |

## Assumptions

- The user's identity and role come from login (not tested here), never from the text of the request.
- The PDF is trusted, and anything scraped or uploaded is not.
- Groq and Langfuse are reputable, but they're still third parties, so we send them the minimum.

The OWASP list used here is the 2025 edition. A newer 2026 edition may exist; check genai.owasp.org before relying on the numbering.
