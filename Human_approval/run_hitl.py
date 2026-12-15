import uuid
from langgraph.types import Command
from graph import app


def show_review(info: dict):
    print("\n" + "=" * 60)
    print(f"HUMAN REVIEW – round {info['round']}")
    print("=" * 60)
    print(info["recommendation"])
    if info["validation_issues"]:
        print("\nValidator flagged:")
        for issue in info["validation_issues"]:
            print(" -", issue)


def ask_human() -> dict:
    action = input("\n[a]pprove / [r]eject / [c]hanges: ").strip().lower()
    action = {"a": "approve", "r": "reject", "c": "changes"}.get(action, action)

    feedback = ""
    if action in ("reject", "changes"):
        feedback = input("Feedback (enter to skip): ").strip()
    return {"action": action, "feedback": feedback}


def run(question: str):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = app.invoke({"question": question}, config)

    # keep going while the graph is paused waiting for a human
    while "__interrupt__" in result:
        show_review(result["__interrupt__"][0].value)
        decision = ask_human()
        print("...resuming")
        result = app.invoke(Command(resume=decision), config)

    print("\n" + "=" * 60)
    print("STATUS:", result["status"].upper())
    print("PATH:", " -> ".join(result["trace"]))
    print("=" * 60)
    print(result["final_answer"])


if __name__ == "__main__":
    q = input("What do you want recommendations for? ").strip()
    run(q or "Recommend how to add search to our support docs.")