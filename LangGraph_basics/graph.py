from langgraph.graph import StateGraph, START, END

from state import GraphState
from nodes import intake, retrieve, draft, validate, finalize, no_answer, MAX_ATTEMPTS


def route_after_retrieve(state: GraphState) -> str:
    if state["docs"]:
        return "draft"
    return "no_answer"


def route_after_validate(state: GraphState) -> str:
    if state["validation"]["passed"]:
        return "finalize"
    if state["attempts"] >= MAX_ATTEMPTS:
        return "finalize"
    if state["validation"]["missing_topics"]:
        return "retrieve"
    return "draft"

builder = StateGraph(GraphState)

# nodes
builder.add_node("intake", intake)
builder.add_node("retrieve", retrieve)
builder.add_node("draft", draft)
builder.add_node("validate", validate)
builder.add_node("finalize", finalize)
builder.add_node("no_answer", no_answer)

# normal edges: always go this way
builder.add_edge(START, "intake")
builder.add_edge("intake", "retrieve")
builder.add_edge("draft", "validate")
builder.add_edge("finalize", END)
builder.add_edge("no_answer", END)

# conditional edges: the router picks the next node
builder.add_conditional_edges("retrieve", route_after_retrieve, ["draft", "no_answer"])
builder.add_conditional_edges("validate", route_after_validate, ["finalize", "retrieve", "draft"])

app = builder.compile()

if __name__ == "__main__":
    print(app.get_graph().draw_mermaid())

    questions = [
        "What is semantic search?",
        "Who won the 2022 FIFA World Cup?",
    ]
    for q in questions:
        result = app.invoke({"question": q})
        print(f"\nQ: {q}")
        print("path:", " -> ".join(result["trace"]))
        print(result["final_answer"][:300])

    print("\n--- demo: forced validation failure ---")
    result = app.invoke({"question": "What is vector search?", "demo_fail_once": True})
    print("path:", " -> ".join(result["trace"]))