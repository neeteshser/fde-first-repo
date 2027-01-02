"""LangGraph workflow: analyse -> retrieve -> draft -> validate (-> draft again) -> finalize.
A checkpointer keyed by session_id keeps each session's spec, plan and history between requests."""
import json
import operator
import time
import uuid
from pathlib import Path
from typing import Annotated, List, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

import agents
import guard
import rag
import reliability as rel
from config import settings
from mcp_client import mcp_tools

MAX_DRAFTS = 2                    # first draft + one retry after validation
MAX_SOURCES = 8                   # sources sent to the drafter (token budget)
PER_QUERY = 2                     # best hits per query, so every need gets a source
LOCAL_CHECKLISTS = json.loads((Path(settings.knowledge_dir) / "checklists.json").read_text())


def per_run(old, new):
    """Reducer for lists that collect during one run: None (sent at the start of a run) empties them."""
    return [] if new is None else (old or []) + new


class State(TypedDict, total=False):
    # kept across the session (checkpointer)
    session_id: str
    turn: int
    spec: dict
    steps: List[dict]
    history: Annotated[List[dict], operator.add]
    # this run only
    request_id: str
    requirement: str
    redacted: List[str]           # kinds of sensitive data removed from the requirement
    blocked: bool                 # prompt injection found: no LLM call
    spec_ok: bool
    sources: List[dict]
    checklists: List[dict]
    draft: Optional[dict]
    drafts: int
    problems: List[str]
    status: str
    summary: str
    plan_steps: List[dict]
    risks: List[str]
    warnings: Annotated[List[str], per_run]
    trace: Annotated[List[str], per_run]


def safe(name, fn):
    """A failing node never crashes the graph: the error becomes a warning and routing handles it."""
    def run(state):
        rel.request_id.set(state.get("request_id", "-"))
        rel.current_agent.set(name)
        try:
            out = fn(state)
        except Exception as e:
            err = rel.classify(e)
            rel.event("node_failed", node=name, kind=err.kind, message=rel.safe_message(e))
            out = {"warnings": [f"{name} failed: {err.kind}"], "trace": [f"{name}(ERROR {err.kind})"]}
        return out
    return run


# ---------- nodes ----------
def analyse(state):
    if state.get("blocked"):
        return {"trace": ["analyse(blocked)"]}
    previous = state.get("spec") if state.get("turn", 1) > 1 else None
    spec = agents.analyse(state["requirement"], previous, state.get("history", []))
    return {"spec": spec.model_dump(), "spec_ok": True, "trace": [f"analyse(in_scope={spec.in_scope})"]}


def tool(name, local, **args):
    """MCP first; if the server is down or the call fails, run the same thing in-process."""
    try:
        return mcp_tools.call(name, **args), None
    except rel.AgentError as e:
        return local(**args), f"mcp {name} {e.kind}: used local fallback"


def retrieve(state):
    spec = state["spec"]
    queries = (spec.get("search_queries") or [])[:6] or [state["requirement"]]
    follow_up = state.get("turn", 1) > 1
    if follow_up:                                  # search the new ask first, so it isn't crowded out
        queries = [state["requirement"]] + queries
    found, warnings, keep = {}, set(), set()
    for i, q in enumerate(queries):
        hits, warn = tool("search_documents", lambda query, top_k: rag.search(query, top_k, vector=False), query=q,
                          top_k=PER_QUERY)
        warnings.update([warn] if warn else [])
        if follow_up and i == 0:
            keep = {h["id"] for h in hits}
        for h in hits:
            if h["id"] not in found or h["score"] > found[h["id"]]["score"]:
                found[h["id"]] = h
    ranked = sorted(found.values(), key=lambda s: (s["id"] not in keep, -s["score"]))
    sources = ranked[:MAX_SOURCES + len(keep)]

    checklists = []
    for topic in dict.fromkeys(spec.get("checklist_topics", [])):          # unique, in order
        data, warn = tool("get_checklist", local_checklist, topic=topic, level="basic")
        warnings.update([warn] if warn else [])
        checklists.append(data)
    via = "local" if warnings else "mcp"
    return {"sources": sources, "checklists": checklists, "warnings": sorted(warnings),
            "trace": [f"retrieve({via}, {len(sources)} sources, {len(checklists)} checklists)"]}


def local_checklist(topic, level="all"):
    data = LOCAL_CHECKLISTS[topic]
    return {"topic": topic, "title": data["title"],
            "items": [i["step"] for i in data["items"] if level == "all" or i["level"] == level]}


def draft(state):
    previous = [s["title"] for s in state.get("steps", [])] if state.get("turn", 1) > 1 else []
    d = agents.draft(state["spec"], state["sources"], state["checklists"], state.get("problems", []), previous)
    d = d.model_dump()
    for step in d["steps"]:                       # the model sometimes writes "[acd_routing#3]": keep just the id
        step["citations"] = [c.strip().strip("[]").strip() for c in step["citations"]]
    return {"draft": d, "drafts": state.get("drafts", 0) + 1,
            "trace": [f"draft(#{state.get('drafts', 0) + 1}, {len(d['steps'])} steps)"]}


def validate(state):
    """Rule checks, no LLM: every step cites a real source, and there are enough steps."""
    ids = {s["id"] for s in state["sources"]}
    problems = []
    steps = state["draft"]["steps"]
    if len(steps) < 2:
        problems.append("the plan needs at least 2 steps")
    for s in steps:
        if not s["citations"]:
            problems.append(f"step '{s['title']}' has no citation")
        bad = [c for c in s["citations"] if c not in ids]
        if bad:
            problems.append(f"step '{s['title']}' cites unknown sources {bad}")
    return {"problems": problems, "trace": [f"validate({len(problems)} problems)"]}


BLOCKED_TEXT = ("This request was blocked: it contains instructions to the assistant. "
                "Describe the customer's CXone requirement instead.")
FALLBACK_TEXT = ("The assistant can't draft a plan right now (the language model is unavailable or gave an "
                 "unusable answer). "
                 "Below are the checklists and knowledge-base sections that match your requirement.")
KEYWORDS = {                      # fallback only: pick checklists by simple word match
    "ivr": ["ivr", "menu", "prompt", "language", "spanish"],
    "routing": ["route", "routing", "vip", "skill", "agent"],
    "callback": ["callback", "call back", "wait"],
    "compliance": ["record", "pci", "card", "payment", "gdpr"],
    "integrations": ["api", "crm", "integration", "lookup", "balance"],
    "go_live": ["go-live", "go live", "launch", "test"],
}


def finalize(state):
    rel.request_id.set(state.get("request_id", "-"))
    spec, d = state.get("spec") or {}, state.get("draft")
    sources, checklists, steps, risks = state.get("sources", []), state.get("checklists", []), [], []

    if state.get("blocked"):
        status, summary, sources, checklists = "out_of_scope", BLOCKED_TEXT, [], []
    elif not state.get("spec_ok") or (spec.get("in_scope") and not d):     # LLM down: deterministic answer
        status, summary = "fallback", FALLBACK_TEXT
        text = state["requirement"].lower()
        if not sources:
            sources = rag.search(state["requirement"], 4, vector=False)
        if not checklists:
            checklists = [local_checklist(t, "basic") for t, kws in KEYWORDS.items() if any(k in text for k in kws)]
    elif not spec.get("in_scope"):
        status = "out_of_scope"
        summary = "This assistant only covers CXone contact-centre implementations."
        sources, checklists = [], []
    else:
        steps, risks, summary = d["steps"], d["risks"], d["summary"]
        problems = state.get("problems", [])
        status = "needs_review" if problems else "complete"
        if problems:
            risks = risks + [f"Validation: {p}" for p in problems]

    turn = {"turn": state.get("turn", 1), "requirement": state["requirement"], "status": status,
            "summary": summary}
    warnings = []
    if state.get("blocked"):
        warnings.append("blocked: possible prompt injection")
    if state.get("redacted"):
        warnings.append(f"removed sensitive data before processing: {', '.join(state['redacted'])}")
    rel.event("finished", status=status, turn=turn["turn"])
    return {"status": status, "summary": summary, "risks": risks, "sources": sources, "checklists": checklists,
            "steps": steps or state.get("steps", []),          # the session remembers the latest real plan
            "plan_steps": steps, "history": [turn], "warnings": warnings, "trace": ["finalize"]}


# ---------- routing ----------
def after_analyse(state):
    if state.get("blocked") or not state.get("spec_ok"):
        return "finalize"
    return "retrieve" if state["spec"]["in_scope"] else "finalize"


def after_draft(state):
    return "validate" if state.get("draft") else "finalize"


def after_validate(state):
    return "draft" if state["problems"] and state["drafts"] < MAX_DRAFTS else "finalize"


builder = StateGraph(State)
for name, fn in {"analyse": analyse, "retrieve": retrieve, "draft": draft, "validate": validate}.items():
    builder.add_node(name, safe(name, fn))
builder.add_node("finalize", finalize)
builder.add_edge(START, "analyse")
builder.add_conditional_edges("analyse", after_analyse, ["retrieve", "finalize"])
builder.add_edge("retrieve", "draft")
builder.add_conditional_edges("draft", after_draft, ["validate", "finalize"])
builder.add_conditional_edges("validate", after_validate, ["draft", "finalize"])
builder.add_edge("finalize", END)
memory = MemorySaver()
app = builder.compile(checkpointer=memory)


# ---------- sessions ----------
SESSIONS = {}           # session_id -> last used (time); the state itself lives in the checkpointer


def new_session_id():
    return "ses-" + uuid.uuid4().hex[:12]


def expire_sessions():
    cutoff = time.time() - settings.session_ttl_minutes * 60
    old = [s for s, t in SESSIONS.items() if t < cutoff]
    while len(SESSIONS) - len(old) >= settings.max_sessions:            # too many: drop the oldest too
        old.append(min((s for s in SESSIONS if s not in old), key=SESSIONS.get))
    for s in old:
        delete_session(s)


def delete_session(session_id):
    SESSIONS.pop(session_id, None)
    memory.delete_thread(session_id)


def get_session(session_id):
    if session_id not in SESSIONS:
        return None
    return app.get_state({"configurable": {"thread_id": session_id}}).values


def run(requirement, session_id=None, request_id=None, faults=None):
    """One turn. session_id=None starts a new session; an unknown id raises KeyError."""
    expire_sessions()
    if session_id is None:
        session_id = new_session_id()
    elif session_id not in SESSIONS:
        raise KeyError(session_id)
    SESSIONS[session_id] = time.time()
    config = {"configurable": {"thread_id": session_id}, "recursion_limit": 20}
    previous = app.get_state(config).values
    rid = request_id or rel.new_request_id()
    rel.request_id.set(rid)
    rel.set_faults(faults)
    requirement, redacted = guard.redact(requirement)      # before the LLM, the logs and the session store
    rel.event("started", session=session_id, turn=previous.get("turn", 0) + 1)
    try:
        return app.invoke({
            "session_id": session_id, "turn": previous.get("turn", 0) + 1, "request_id": rid,
            "requirement": requirement, "redacted": redacted, "blocked": guard.looks_like_injection(requirement),
            "spec_ok": False, "sources": [], "checklists": [], "draft": None, "drafts": 0, "problems": [],
            "plan_steps": [], "warnings": None, "trace": None}, config)
    finally:
        rel.set_faults(None)
