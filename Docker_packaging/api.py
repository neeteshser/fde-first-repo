"""FastAPI wrapper around the Day 23 multi-agent workflow."""
import re
import time
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from config import settings
import reliability as rel

rel.setup_logging(level=settings.log_level)       # JSON lines to stdout -> docker logs
import tools                                       # noqa: E402  loads the PDF and the embeddings
from graph import run                              # noqa: E402

tools._vector_search("warm up", 1)                 # first embedding is slow: pay it at startup, not on a request
app = FastAPI(title="Search Agent API", version="1.0.0",
              docs_url="/docs" if settings.is_dev else None,          # no API explorer in prod
              redoc_url=None, openapi_url="/openapi.json" if settings.is_dev else None)
STARTED = time.time()
SAFE_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


class AskRequest(BaseModel, extra="forbid"):
    request: str = Field(min_length=3, max_length=settings.max_request_chars)
    simulate: Optional[Dict[str, List[Optional[str]]]] = Field(
        None, description='dev only: fault injection, e.g. {"llm": ["quota"]}')


class Reference(BaseModel):
    page: int
    source: str
    score: float
    text: str


class AskResponse(BaseModel):
    request_id: str
    status: str
    answer: str
    references: List[Reference]
    problems: List[str]
    seconds: float
    trace: Optional[List[str]] = None              # dev only


# ---------- every response carries a request id ----------
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    given = request.headers.get("X-Request-ID", "")
    rid = given if SAFE_ID.fullmatch(given) else rel.new_request_id()   # never trust odd ids (log injection)
    request.state.request_id = rid
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


# ---------- any crash: generic message out, details in the log ----------
@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    rid = getattr(request.state, "request_id", "-")
    rel.request_id.set(rid)
    rel.event("unhandled_error", path=request.url.path, message=rel.safe_message(exc))
    return JSONResponse(status_code=500, headers={"X-Request-ID": rid},
                        content={"error": "internal_error", "request_id": rid})


@app.get("/health")
def health():
    """Liveness: the process is up. No LLM call, cheap enough for Docker's HEALTHCHECK."""
    return {"status": "ok", "uptime_seconds": round(time.time() - STARTED)}


@app.get("/ready")
def ready():
    """Readiness: the knowledge base is loaded and a key is configured (the key itself is never shown)."""
    return {"ready": len(tools.CHUNKS) > 0, "env": settings.app_env, "chunks": len(tools.CHUNKS),
            "llm_model": settings.llm_model, "llm_key_set": bool(settings.groq_api_key.get_secret_value())}


@app.get("/config")
def config():
    if not settings.is_dev:
        raise HTTPException(status_code=404, detail="Not Found")
    return settings.public()


@app.post("/ask", response_model=AskResponse, response_model_exclude_none=True)
def ask(body: AskRequest, request: Request):
    if body.simulate and not settings.is_dev:
        raise HTTPException(status_code=400, detail="simulate is only available when APP_ENV=dev")
    start = time.time()
    result = run(body.request, faults=body.simulate, request_id=request.state.request_id)
    return AskResponse(
        request_id=result["request_id"],
        status=result["status"],
        answer=result.get("answer", ""),
        references=[Reference(**{k: r[k] for k in ("page", "source", "score")}, text=r["text"][:300])
                    for r in result.get("references", [])],
        problems=sorted({f"{e['agent']}: {e['kind']}" for e in result.get("errors", [])}),
        seconds=round(time.time() - start, 2),
        trace=result["trace"] if settings.is_dev else None,
    )