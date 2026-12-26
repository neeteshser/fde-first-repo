# Search Agent API in Docker – Build and Run Guide (Day 24)

This is my Day 23 multi-agent workflow (analyst → retriever → designer, with retries, fallback and cache) behind a FastAPI app, packaged as one Docker image. The same image runs in dev or prod; only the environment variables change. The API key is never inside the image.

## What you need

- Docker Desktop, running (`docker version` shows a Server section)
- A Groq API key
- About 3 GB of free disk space

## 1. Configure

```bash
cd Docker_packaging
cp .env.example .env        # then put your key in .env
```

`.env` is ignored by git and by Docker (`.dockerignore`), so it can't end up in a commit or in the image.

| Variable | Default | Notes |
|---|---|---|
| GROQ_API_KEY | – | required, secret |
| APP_ENV | `prod` (image), `dev` (compose) | dev turns on /docs, /config, trace and fault simulation |
| LLM_MODEL | openai/gpt-oss-20b | |
| LLM_TIMEOUT | 25 | seconds |
| LLM_RATE_LIMIT_PER_MIN | 20 | client-side limit |
| CACHE_TTL_SECONDS | 3600 | |
| MAX_REQUEST_CHARS | 1000 | longer requests get a 422 |
| LOG_LEVEL | INFO | |

## 2. Build

```bash
docker build -t search-agent-api:1.0 .
```

The first build takes about 6 minutes. After a code-only change it takes about 3 seconds, because the dependency layers come from the cache.

What's in the image (2.28 GB):

| Layer | Size |
|---|---|
| python:3.12-slim | ~120 MB |
| torch (CPU only) | 612 MB |
| other libraries | 909 MB |
| embedding model, baked in | 92 MB |
| app code + PDF | < 1 MB |

## 3. Run

**Dev (local testing):**
```bash
docker compose up -d
docker compose ps            # wait for (healthy), about 30–60s
```
The API is at http://localhost:8000 and the docs are at http://localhost:8000/docs.

**Prod mode (same image, locked down):**
```bash
docker run -d --name agent-prod -p 8001:8000 --env-file .env search-agent-api:1.0
```

**Stop:**
```bash
docker compose down
docker rm -f agent-prod
```

## 4. Use the API

| Endpoint | What it does | Dev | Prod |
|---|---|---|---|
| GET /health | the process is up (used by the HEALTHCHECK) | ✓ | ✓ |
| GET /ready | index loaded, key configured (the key is never shown) | ✓ | ✓ |
| POST /ask | runs the workflow | ✓ + trace | ✓ |
| GET /config | settings without secrets | ✓ | 404 |
| GET /docs | interactive API page | ✓ | 404 |

```bash
curl -s -X POST localhost:8000/ask -H 'content-type: application/json' \
  -d '{"request": "What is vector search?"}'
```

The response has `request_id`, `status` (complete / partial / fallback / …), `answer`, `references`, `problems` and `seconds`. Every response also has an `X-Request-ID` header. Send your own and it's kept.

In dev you can simulate failures:
```bash
-d '{"request": "hybrid search ranking", "simulate": {"llm": ["quota"]}}'
```
In prod, the same request gets a 400.

## 5. Test

```bash
python test_container.py dev     # against :8000
python test_container.py prod    # against :8001
```

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `curl` returns nothing or `000` right after start | the app is still loading the model | wait for `(healthy)` in `docker ps` |
| Container exits, logs say `Config error: missing or invalid ['GROQ_API_KEY']` (exit code 1) | no key passed | add `--env-file .env` or `-e GROQ_API_KEY=...` |
| `/ask` returns `fallback` with `analyst: bad_request` | wrong key (Groq 401) | fix the key in `.env`, then restart the container |
| `port is already allocated` | something else uses that port | use another host port (`-p 8003:8000`) or stop the other container |
| First request slow, log shows `vector_search` timeouts | first embedding warms up the model | already fixed: api.py warms up at startup |
| A code change doesn't show up | the container still runs the old image | `docker compose up -d --build` |

To follow one request through the logs:
```bash
docker compose logs --tail 50
docker logs docker_packaging-api-1 2>&1 | grep req-0b47eaaf
```
Logs are JSON lines on stdout, and every line has the request ID.

## Secrets hygiene

- No key in the code, the Dockerfile or the image. It's passed only when the container starts.
- `.dockerignore` blocks `.env`, tests, the venv and logs from the build.
- `.env` here holds only `GROQ_API_KEY`. The container doesn't get keys it doesn't need.
- The key is a `SecretStr`: printing the settings shows `**********`, and `/config` and `/ready` never show it.
- Error messages in the logs have keys redacted.
- The container runs as `appuser`, not root.

How I checked:
```bash
docker run --rm --entrypoint sh search-agent-api:1.0 -c 'ls -a /app'                  # no .env
docker run --rm --entrypoint sh search-agent-api:1.0 \
  -c 'grep -rlE "gsk_[A-Za-z0-9]{20,}" /app /opt/hf /home | wc -l'                      # 0
docker history --no-trunc search-agent-api:1.0 | grep -ci groq_api_key                 # 0
docker logs docker_packaging-api-1 2>&1 | grep -cE 'gsk_[A-Za-z0-9]{20,}'              # 0
```

## Results

| Check | Result |
|---|---|
| Image builds | ✓ 2.28 GB, rebuild after a code change ~3s |
| Container health | ✓ `healthy` in dev and prod |
| API tests, dev | **16/16** |
| API tests, prod | **14/14** |
| Real answer | complete, with references |
| Same question again (cache) | 0.49s, 0 LLM calls |
| Simulated vector outage | keyword fallback, complete |
| Simulated quota gone | fallback in 0.11s |
| Validation | empty, too long, missing and unknown fields → 422 |
| Prod lockdown | /docs and /config 404, simulate 400, no trace |
| Keys in image, history and logs | 0 |
| Missing key | clean exit code 1 with a one-line message |
| First request in a fresh container | 37.8s before the warm-up fix, 3.05s after |

## What went wrong and how I fixed it

- **Slow first request.** In a fresh container the first vector search timed out twice (5s limit) while the model warmed up. The reliability layer recovered, but the request took 37.8s. Now api.py runs one dummy search at startup, and the first real request takes about 3s.
- **An empty key was accepted.** `GROQ_API_KEY=` passed validation, so the app would start and only fail later. Now the key must not be empty, and the app stops at startup.
- **The cache hid a simulated failure.** A fault test reused a question that was already cached, so the fault never fired. Fault tests now use a fresh question.
- **No logs folder.** Logging to a file crashed when `logs/` didn't exist. `setup_logging` now creates it, and in Docker we log to stdout anyway.
- **Dev files in the image.** My first build included `requirements-dev.txt`. I added it and the test script to `.dockerignore`.

## What I learned

- Build once, configure per environment. Dev and prod are the same image with different variables.
- The order of the Dockerfile matters: dependencies first, code last, so changing code doesn't reinstall 1.5 GB of libraries.
- Most of the image is ML libraries, not my code. Using CPU-only torch keeps it at 2.3 GB instead of 5+ GB.
- Bake the model into the image. Startup doesn't depend on Hugging Face being up, and it works offline.
- A container needs a moment to start. `/health` and `HEALTHCHECK` tell you when it's actually ready.
- Logging to stdout is the container way: `docker logs` plus request IDs made every problem easy to find.
