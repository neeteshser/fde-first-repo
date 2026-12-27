import time

from langgraph.graph import END, START, StateGraph

import reliability as rel
from agents import analyst, designer, retriever, retriever_fallback
from state import State
from tools import keyword_search

# ---------- limits ----------
MAX_STEPS = 10              # agent steps per run
MAX_RETRIEVAL_ROUNDS = 2    # search rounds per run
MAX_RETRIES = 0             # call-level retries (reliability.py) already ran; an agent error = give up
WORKFLOW_TIMEOUT = 180      # seconds for the whole run


# ---------- error wrapper: an agent crash never crashes the graph ----------
def safe(name, fn):
    def run(state):
        rel.request_id.set(state.get("request_id", "-"))    # every log line carries the request id
        rel.current_agent.set(name)
        retries = dict(state.get("retries", {}))
        try:
            out = fn(state)
            retries[name] = 0
        except Exception as e:
            err = rel.classify(e)
            retries[name] = retries.get(name, 0) + 1
            rel.event("agent_failed", kind=err.kind, message=rel.safe_message(e))
            out = {"errors": [{"agent": name, "kind": err.kind, "message": rel.safe_message(e)}],
                   "trace": [f"{name}(ERROR {err.kind})"]}
        out["retries"] = retries
        out["steps"] = state.get("steps", 0) + 1
        return out
    return run


# ---------- supervisor: reads state, picks the next agent ----------
def supervisor(state):
    r = state.get("retries", {})
    spec = state.get("spec")
    design = state.get("design")
    refs = state.get("references", [])

    def gave_up(name):
        return r.get(name, 0) > MAX_RETRIES

    if state.get("steps", 0) >= MAX_STEPS:
        nxt, why = "finalize", "step limit"
    elif time.time() - state["started_at"] > WORKFLOW_TIMEOUT:
        nxt, why = "finalize", "workflow timeout"

    elif not spec:
        nxt, why = ("finalize", "analyst failed") if gave_up("analyst") else ("analyst", "need spec")
    elif spec["request_type"] == "off_topic":
        nxt, why = "finalize", "off topic"

    elif (state.get("queries") and state.get("retrieval_rounds", 0) < MAX_RETRIEVAL_ROUNDS
          and not gave_up("retriever_fallback")):
        if not gave_up("retriever"):
            nxt, why = "retriever", "need references"
        else:
            nxt, why = "retriever_fallback", "vector search failed"
    elif not refs:
        nxt, why = "finalize", "no references"

    elif not design or len(refs) > design["refs_used"]:
        nxt, why = ("finalize", "designer failed") if gave_up("designer") else ("designer", "need design")
    else:
        nxt, why = "finalize", "done"

    return {"next": nxt, "trace": [f"supervisor -> {nxt} ({why})"]}


# ---------- Step 7: deterministic fallback (fixed text, no LLM) ----------
FALLBACK = {
    "llm_down": "The assistant can't generate an answer right now. These pages of the guide match "
                "your question and may help:",
    "nothing": "The assistant is temporarily unavailable and no matching pages were found. "
               "Please try again in a few minutes.",
}


def fallback_answer(request):
    """No LLM: keyword search on the raw request, fixed wording. Same input -> same output."""
    try:
        hits = keyword_search(request)
    except Exception:
        hits = []
    if not hits:
        return FALLBACK["nothing"], []
    return FALLBACK["llm_down"], hits


# ---------- finalize: one consolidated answer with references ----------
def finalize(state):
    rel.request_id.set(state.get("request_id", "-"))
    rel.current_agent.set("finalize")
    spec = state.get("spec") or {}
    design = state.get("design") or {}
    refs = state.get("references", [])

    if not spec:                                            # analyst (LLM) failed -> fallback
        status = "fallback"
        body, refs = fallback_answer(state["request"])
    elif spec["request_type"] == "off_topic":
        status, body = "off_topic", "This request is outside the search-technology knowledge base."
    elif not refs:
        status, body = "no_answer", "No relevant information found in the documents."
    elif not design:
        status, body = "partial", "Solution design failed. References found so far are listed below."
    else:
        status = "complete_with_gaps" if design["missing_topics"] else "complete"
        body = design["solution"]

    lines = [f"STATUS: {status}", "", body]
    if design.get("missing_topics"):
        lines += ["", "Not covered by the documents: " + ", ".join(design["missing_topics"])]
    if refs:
        lines += ["", "References:"]
        lines += [f"- page {x['page']} ({x['source']}, {x['score']}): {x['text'][:90]}..." for x in refs]
    if state.get("errors"):                                 # the user sees kinds only; details are in the log
        kinds = sorted({f"{e['agent']}: {e['kind']}" for e in state["errors"]})
        lines += ["", "Problems handled: " + "; ".join(kinds)]
    lines += ["", f"Request ID: {state.get('request_id', '-')}"]

    rel.event("finished", status=status, errors=len(state.get("errors", [])))
    return {"final_output": "\n".join(lines), "status": status, "answer": body, "references": refs,
            "trace": ["finalize"]}


# ---------- graph: every agent reports back to the supervisor ----------
AGENTS = {"analyst": analyst, "retriever": retriever,
          "retriever_fallback": retriever_fallback, "designer": designer}

builder = StateGraph(State)
builder.add_node("supervisor", supervisor)
for name, fn in AGENTS.items():
    builder.add_node(name, safe(name, fn))
    builder.add_edge(name, "supervisor")
builder.add_node("finalize", finalize)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", lambda s: s["next"], list(AGENTS) + ["finalize"])
builder.add_edge("finalize", END)
app = builder.compile()


def run(request, faults=None, request_id=None):
    rid = request_id or rel.new_request_id()
    rel.request_id.set(rid)
    rel.set_faults(faults)                                  # Step 9: simulated failures (empty normally)
    rel.event("started", request=request[:100])
    try:
        return app.invoke({"request": request, "request_id": rid, "started_at": time.time(), "steps": 0},
                          {"recursion_limit": 30})
    finally:
        rel.set_faults(None)


if __name__ == "__main__":
    rel.setup_logging("logs/reliability.log")
    result = run("What is vector search?", faults={"vector_search": ["unavailable"] * 4})
    print("\n".join(result["trace"]))
    print()
    print(result["final_output"])
