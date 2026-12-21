import time

from langgraph.graph import StateGraph, START, END

from state import State
from agents import analyst, retriever, retriever_fallback, designer
from agents import analyst, retriever, retriever_fallback, designer
from observability import langfuse
from tools import MODEL

# ---------- limits ----------
MAX_STEPS = 10              # agent steps per run
MAX_RETRIEVAL_ROUNDS = 2    # search rounds per run
MAX_RETRIES = 1             # extra tries per agent after a failure
WORKFLOW_TIMEOUT = 180      # seconds for the whole run

# ---------- stage names shown in Langfuse ----------
STAGES = {"analyst": "1 Requirement Analysis", "retriever": "2 Knowledge Retrieval",
          "retriever_fallback": "2 Knowledge Retrieval (fallback)", "designer": "3 Solution Design"}


# ---------- error wrapper + stage span: an agent crash never crashes the graph ----------
def safe(name, fn):
    def run(state):
        retries = dict(state.get("retries", {}))
        with langfuse.start_as_current_observation(name=STAGES[name], as_type="agent",
                                                   input={"queries": state.get("queries")}) as span:
            try:
                out = fn(state)
                retries[name] = 0
                span.update(output=out["trace"][0])
            except Exception as e:
                retries[name] = retries.get(name, 0) + 1
                msg = f"{type(e).__name__}: {e}"
                span.update(level="ERROR", status_message=msg)
                out = {"errors": [f"{name}: {msg}"], "trace": [f"{name}(ERROR)"]}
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
            nxt, why = "retriever", ("retry" if r.get("retriever") else "need references")
        else:
            nxt, why = "retriever_fallback", "vector search failed"
    elif not refs:
        nxt, why = "finalize", "no references"

    elif not design or len(refs) > design["refs_used"]:
        if gave_up("designer"):
            nxt, why = "finalize", "designer failed"
        else:
            nxt, why = "designer", ("retry" if r.get("designer") else "need design")
    else:
        nxt, why = "finalize", "done"

    limit_hit = why in ("step limit", "workflow timeout")
    langfuse.create_event(name=f"supervisor -> {nxt}", output={"next": nxt, "why": why},
                          level="WARNING" if limit_hit else None)
    return {"next": nxt, "trace": [f"supervisor -> {nxt} ({why})"]}


# ---------- finalize: one consolidated answer with references ----------
def finalize(state):
    spec = state.get("spec") or {}
    design = state.get("design") or {}
    refs = state.get("references", [])

    if not spec:
        status, body = "failed", "Could not understand the request."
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
    if state.get("errors"):
        lines += ["", "Errors handled: " + "; ".join(state["errors"])]

    return {"final_output": "\n".join(lines), "status": status, "trace": ["finalize"]}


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

def run(request, demo="", case="", tags=()):
    with langfuse.start_as_current_span(name="orchestration-run",
                                        input={"request": request, "demo": demo}) as root:
        result = app.invoke({"request": request, "demo": demo, "started_at": time.time(), "steps": 0},
                            {"recursion_limit": 30})
        status = result["status"]
        bad = status in ("failed", "partial")
        root.update(output=result["final_output"], level="ERROR" if bad else None,
                    status_message=f"status: {status}" if bad else None)
        langfuse.update_current_trace(
            input={"request": request}, output=result["final_output"],
            tags=[MODEL, status] + ([demo] if demo else []) + list(tags),
            metadata={"case": case, "steps": result.get("steps"),
                      "retrieval_rounds": result.get("retrieval_rounds"),
                      "errors": len(result.get("errors", []))})
        result["trace_id"] = langfuse.get_current_trace_id()
    langfuse.flush()          # send everything before the script ends
    return result


if __name__ == "__main__":
    result = run("What is vector search?", demo="retriever_error")
    print("\n".join(result["trace"]))
    print()
    print(result["final_output"])
    print("\ntrace:", langfuse.get_trace_url(trace_id=result["trace_id"]))