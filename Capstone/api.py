"""CXone Implementation Assistant API: FastAPI on top of the LangGraph workflow, RAG and the MCP server."""
import re
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

import reliability as rel
from config import settings

rel.setup_logging(level=settings.log_level)        # JSON lines to stdout
import graph  # noqa: E402  loads the workflow and the knowledge base (the model lives in the MCP server)
import rag  # noqa: E402
from mcp_client import mcp_tools  # noqa: E402
from schemas import ErrorResponse, PlanRequest, PlanResponse, SessionView  # noqa: E402

SAFE_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
ERRORS = {code: {"model": ErrorResponse} for code in (400, 404, 422)}     # documented in /docs


@asynccontextmanager
async def lifespan(app):
    mcp_tools.start()             # if it fails the app still runs, using local search and checklists
    yield
    mcp_tools.stop()


app = FastAPI(title="CXone Implementation Assistant", version="1.0.0", lifespan=lifespan,
              docs_url="/docs" if settings.is_dev else None, redoc_url=None,
              openapi_url="/openapi.json" if settings.is_dev else None)


def error(status, code, message, request):
    rid = getattr(request.state, "request_id", "-")
    return JSONResponse(status_code=status, headers={"X-Request-ID": rid},
                        content={"error": {"code": code, "message": message, "request_id": rid}})


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    given = request.headers.get("X-Request-ID", "")
    request.state.request_id = given if SAFE_ID.fullmatch(given) else rel.new_request_id()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]                        # field name and reason only, never the input itself
    where = ".".join(str(x) for x in first["loc"] if x != "body")
    return error(422, "invalid_input", f"{where}: {first['msg']}", request)


@app.exception_handler(StarletteHTTPException)          # ours, and the framework's (unknown path, wrong method)
async def http_error(request: Request, exc: StarletteHTTPException):
    code, _, message = str(exc.detail).partition(": ")
    if not message:                                        # "Not Found" -> not_found
        code, message = code.lower().replace(" ", "_"), code
    return error(exc.status_code, code, message, request)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    rel.event("unhandled_error", path=request.url.path, message=rel.safe_message(exc))
    return error(500, "internal_error", "Something went wrong. Quote the request ID if you report it.", request)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"ready": len(rag.CHUNKS) > 0, "knowledge_sections": len(rag.CHUNKS), "mcp_connected": mcp_tools.up,
            "mcp_tools": mcp_tools.tools, "llm_model": settings.llm_model, "active_sessions": len(graph.SESSIONS)}


@app.post("/v1/plans", response_model=PlanResponse, response_model_exclude_none=True, responses=ERRORS)
def create_plan(body: PlanRequest, request: Request):
    """Submit a requirement (new session) or a follow-up (pass session_id). Returns the drafted plan."""
    if body.simulate and not settings.is_dev:
        raise HTTPException(400, "simulate_not_allowed: simulate only works when APP_ENV=dev")
    start = time.time()
    try:
        s = graph.run(body.requirement, body.session_id, request.state.request_id, body.simulate)
    except KeyError:
        raise HTTPException(404, "session_not_found: unknown or expired session_id") from None
    spec = s.get("spec") if s.get("spec_ok") else None
    return {
        "session_id": s["session_id"], "request_id": s["request_id"], "turn": s["turn"], "status": s["status"],
        "requirements": spec, "summary": s["summary"], "steps": s["plan_steps"], "risks": s["risks"],
        "checklists": s["checklists"], "sources": s["sources"], "warnings": s.get("warnings", []),
        "seconds": round(time.time() - start, 2), "trace": s["trace"] if settings.is_dev else None}


@app.get("/v1/sessions/{session_id}", response_model=SessionView, responses=ERRORS)
def read_session(session_id: str):
    s = graph.get_session(session_id)
    if s is None:
        raise HTTPException(404, "session_not_found: unknown or expired session_id")
    return {"session_id": session_id, "turns": s.get("history", []), "requirements": s.get("spec")}


@app.delete("/v1/sessions/{session_id}", status_code=204, responses=ERRORS)
def end_session(session_id: str):
    if graph.get_session(session_id) is None:
        raise HTTPException(404, "session_not_found: unknown or expired session_id")
    graph.delete_session(session_id)
    return Response(status_code=204)


@app.get("/", include_in_schema=False)
def ui():
    return FileResponse("static/index.html")
