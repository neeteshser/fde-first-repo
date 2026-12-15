from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from state import GraphState
from nodes import (intake, retrieve, draft, validate, human_review, finalize,
                   rejected, handle_error, failed, no_answer,
                   MAX_REVIEWS, MAX_ERRORS)


def route_after_retrieve(state: GraphState) -> str:
    return "draft" if state["docs"] else "no_answer"


def route_after_draft(state: GraphState) -> str:
    return "handle_error" if state.get("error") else "validate"


def route_after_error(state: GraphState) -> str:
    return "draft" if state["error_count"] < MAX_ERRORS else "failed"


def route_after_human(state: GraphState) -> str:
    action = state["human_action"]
    if action == "approve":
        return "finalize"
    if action == "invalid":
        return "human_review"            # ask again
    if state["review_rounds"] >= MAX_REVIEWS:
        return "rejected"                # too many rounds, stop
    if action == "reject" and not state.get("human_feedback"):
        return "rejected"                # plain reject = stop
    return "draft"                       # changes, or reject with a reason = regenerate


builder = StateGraph(GraphState)

builder.add_node("intake", intake)
builder.add_node("retrieve", retrieve)
builder.add_node("draft", draft)
builder.add_node("validate", validate)
builder.add_node("human_review", human_review)
builder.add_node("finalize", finalize)
builder.add_node("rejected", rejected)
builder.add_node("handle_error", handle_error)
builder.add_node("failed", failed)
builder.add_node("no_answer", no_answer)

# normal edges
builder.add_edge(START, "intake")
builder.add_edge("intake", "retrieve")
builder.add_edge("validate", "human_review")
for end_node in ["finalize", "rejected", "failed", "no_answer"]:
    builder.add_edge(end_node, END)

# conditional edges
builder.add_conditional_edges("retrieve", route_after_retrieve, ["draft", "no_answer"])
builder.add_conditional_edges("draft", route_after_draft, ["validate", "handle_error"])
builder.add_conditional_edges("handle_error", route_after_error, ["draft", "failed"])
builder.add_conditional_edges("human_review", route_after_human,
                              ["finalize", "draft", "rejected", "human_review"])

# the checkpointer is what makes pause + resume possible
app = builder.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    from langgraph.types import Command

    config = {"configurable": {"thread_id": "test-1"}}
    result = app.invoke({"question": "Recommend how to add search to our support docs."}, config)

    print("paused?", "__interrupt__" in result)
    print("waiting at:", app.get_state(config).next)
    print(result["__interrupt__"][0].value["recommendation"][:300])

    result = app.invoke(Command(resume={"action": "approve"}), config)
    print("\nstatus:", result["status"])
    print("path:", " -> ".join(result["trace"]))