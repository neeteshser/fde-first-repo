# Day 25: CI pipeline (GitHub Actions)

CI for the Day 24 app in `Docker_packaging/`: the multi-agent workflow plus the FastAPI app. The workflow file lives at the repo root, in `.github/workflows/ci.yml`, because that's the only place GitHub looks.

## The pipeline

```
pull request to main (opened / new commits)   or   push to main
        │
        ├── Lint (ruff) ─────────────┐
        ├── Tests (pytest) ──────────┼──► Docker build + smoke test
        └── Dependency audit ────────┘     (only if lint + tests pass)
            (pip-audit)

all green → PR can be merged      any red → fix before merging
```

| Job | Checks | Time |
|---|---|---|
| Lint | ruff: real bugs (F, B), style (E, W), import order (I) | ~15s |
| Tests | 62 pytest tests: RAG tools, config, reliability, workflow, API endpoints. Fake key, fake LLM, no Groq calls | ~3 min |
| Audit | pip-audit: known vulnerabilities in every installed package | ~3 min |
| Docker | image builds, container gets healthy, /ready, /docs hidden, 422 on bad input, no .env inside | ~6 min |

## Files

| File | Where | What |
|---|---|---|
| ci.yml | `.github/workflows/` | the workflow |
| ruff.toml | `Docker_packaging/` | lint rules |
| pytest.ini, tests/ | `Docker_packaging/` | the test suite |
| requirements-dev.txt | `Docker_packaging/` | test + CI tools (pytest, httpx, ruff, pip-audit) |

## Steps

1. Branch + a local Python 3.12 environment (same as CI)
2. `ci.yml`: workflow, PR trigger, Python setup
3. Ruff: rules + fix what it finds
4. Tests: 62 tests, run locally
5. Push, open the PR, watch the first run
6. Controlled failure: a broken test, and see CI block it
7. Fix: dependency upgrades + documented audit exceptions → green
8. Merge, check the run on main, branch protection (quality gate)
9. CI notes

## Accounts

- `git push` uses your `neeteshser` login (it already works).
- The `gh` CLI on this Mac is logged in as a different account with no push access, so open the PR and change repo settings on github.com.
