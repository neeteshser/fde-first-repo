import uuid
from langgraph.types import Command
from graph import app

Q = "Recommend how to add search to our support docs."

# (name, start input, the human's answers in order)
SAMPLES = [
    ("1. Approve straight away", {"question": Q},
     [{"action": "approve"}]),

    ("2. Request changes, then approve", {"question": Q},
     [{"action": "changes", "feedback": "Keep it to 3 steps and focus on hybrid search."},
      {"action": "approve"}]),

    ("3. Reject (no reason) -> stop", {"question": Q},
     [{"action": "reject"}]),

    ("4. Reject with reason -> regenerate -> approve", {"question": Q},
     [{"action": "reject", "feedback": "Too generic. Recommend vector search only."},
      {"action": "approve"}]),

    ("5. LLM error retried + invalid input", {"question": Q, "demo_error_once": True},
     [{"action": "maybe"}, {"action": "approve"}]),

    ("6. Too many rounds -> rejected", {"question": Q},
     [{"action": "changes", "feedback": "Shorter."},
      {"action": "changes", "feedback": "Even shorter."},
      {"action": "changes", "feedback": "One line only."}]),

    ("7. Off-topic -> no answer, no review", {"question": "Recommend a pizza recipe."},
     []),
]


def run_sample(name, start, answers):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    lines = [f"## {name}", ""]

    result = app.invoke(start, config)
    for answer in answers:
        if "__interrupt__" not in result:
            break
        info = result["__interrupt__"][0].value
        paused_at = app.get_state(config).next
        lines += [f"**Paused at `{paused_at[0]}` (round {info['round']})**", "",
                  "Draft (first 300 chars):", "",
                  "> " + info["recommendation"][:300].replace("\n", " "), "",
                  f"**Human:** `{answer}`", ""]
        result = app.invoke(Command(resume=answer), config)

    lines += [f"**Status:** {result['status']}", "",
              f"**Path:** {' -> '.join(result['trace'])}", "",
              "**Final:**", "", "```", result["final_answer"], "```", ""]
    print(f"{name}: {result['status']}")
    return lines


if __name__ == "__main__":
    out = ["# Sample runs – human approval", ""]
    for name, start, answers in SAMPLES:
        out += run_sample(name, start, answers)

    with open("SAMPLE_RUNS.md", "w") as f:
        f.write("\n".join(out))
    print("saved SAMPLE_RUNS.md")