# Day 24: Docker packaging

The Day 23 multi-agent workflow (analyst → retriever → designer, with retries, fallback and cache), served by FastAPI and packaged as a Docker image. The workflow files are copied from Reliability/.

## What goes where

```
your machine                          image (search-agent-api:1.0)          container (running)
────────────                          ────────────────────────────          ───────────────────
.env  (GROQ_API_KEY)  ── never ──►    python 3.12, torch CPU, libraries     + GROQ_API_KEY from --env-file
Dockerfile            ── build ──►    embedding model (baked in)            + APP_ENV=dev or prod
.dockerignore                         app code, PDF                         port 8000 → your localhost:8000
                                      APP_ENV=prod (safe default)
```

The key only exists in the running container's environment. It's not in the image, the code, the build history or the logs.

## Endpoints

| Endpoint | What it does | Dev | Prod |
|---|---|---|---|
| GET /health | the process is up (used by the Docker HEALTHCHECK) | ✓ | ✓ |
| GET /ready | index loaded, key configured (the key is never shown) | ✓ | ✓ |
| POST /ask | runs the workflow: `{"request": "..."}` | ✓ + trace + `simulate` | ✓ |
| GET /config | settings without secrets | ✓ | 404 |
| GET /docs | interactive API page | ✓ | 404 |

## Settings (environment variables)

| Variable | Default | Secret? |
|---|---|---|
| GROQ_API_KEY | required | yes |
| APP_ENV | prod in the image, dev in compose | no |
| LLM_MODEL | openai/gpt-oss-20b | no |
| LLM_TIMEOUT | 25 | no |
| LLM_RATE_LIMIT_PER_MIN | 20 | no |
| CACHE_TTL_SECONDS | 3600 | no |
| MAX_REQUEST_CHARS | 1000 | no |
| LOG_LEVEL | INFO | no |

## Files

| File | What it does |
|---|---|
| config.py | reads the settings above; the key is a `SecretStr` |
| api.py | FastAPI: request IDs, validation, error handler, dev and prod differences |
| reliability.py, state.py, tools.py, agents.py, graph.py | the Day 23 workflow, now reading config.py and logging to stdout |
| requirements.txt | pinned runtime libraries (torch is installed in the Dockerfile) |
| Dockerfile | how the image is built |
| .dockerignore | what never goes into the image (.env, tests, venv) |
| .env.example | the settings template |
| docker-compose.yml | local dev run |
| test_container.py | calls the running container like a real client |

## Steps

1. Docker setup and check
2. `config.py` + `.env.example`: settings from the environment
3. Wire the workflow to the settings (tools.py, reliability.py, graph.py, state.py)
4. `api.py`, run locally once
5. `requirements.txt` + `Dockerfile` + `.dockerignore`
6. Build the image, look inside it
7. Run it: compose (dev) and `docker run` (prod)
8. `test_container.py`: test the API
9. Troubleshooting: logs, missing key, wrong key, port in use
10. The build and run guide

## Groq budget

About 5 calls in total. Most checks don't call the LLM (validation, health, cache, simulated failures).
