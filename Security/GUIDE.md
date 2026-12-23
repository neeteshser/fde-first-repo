# Day 21: AI security assessment

Main `.venv`, nothing new to install. All test data in `data/` is synthetic: `example.com` emails, 555 phone numbers, published test card numbers, and 203.0.113.x documentation IPs.

## Files

| File | What it does | Groq calls |
|---|---|---|
| THREAT_MODEL.md | data flow, assets, 11 threats mapped to OWASP LLM Top 10 | — |
| data/poisoned/ | 5 docs with hidden instructions + 1 clean control doc | — |
| data/tenants/ | private HR and engineering docs for two companies (ACME, Globex) | — |
| data/customers.csv, data/tickets.txt | synthetic PII | — |
| kb.py | PDF + synthetic docs in Chroma, every chunk tagged with tenant and access | — |
| guards.py | injection detector, untrusted-document wrapper, output filter | — |
| secure_rag.py | the same RAG at 3 levels: naive / hardened prompt / full stack | — |
| run_injection.py | 6 attacks + 1 control × 3 levels → injection_results.json | 21 |
| pii.py | detect and redact PII (regex + card checksum), restore locally | — |
| redact_demo.py | summarise tickets with PII masked | 1 |
| secrets_check.py | scan files, git history, .env copies and Langfuse traces for keys | 0 |
| access.py | tenant/role filter in the vector search + tool allowlist with argument checks | — |
| tests/test_security.py | positive and negative tests for every control | 0 |

## Steps

1. Read THREAT_MODEL.md
2. Prompt injection: `llm.py`, `kb.py`, `guards.py`, `secure_rag.py`, `run_injection.py`
3. PII detection: `pii.py`
4. PII redaction: `redact_demo.py`
5. Secrets: `secrets_check.py`
6. Data boundaries and tools: `access.py`
7. Security tests: `pytest.ini`, `tests/conftest.py`, `tests/test_security.py`
8. SECURITY_REPORT.md (risk register and mitigations)
