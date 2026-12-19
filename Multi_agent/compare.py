import time

import crew_app
import graph_app

REQUESTS = [
    "We run an online store. Users search by exact product names and also by vague "
    "descriptions like 'shoes for rainy days'. Recommend a search approach.",

    "We need search for our internal IT helpdesk articles. It must understand questions "
    "phrased in different ways, and must cost under $200 a month. Recommend an approach.",
]


def timed(fn, request):
    start = time.time()
    try:
        result = fn(request)
    except Exception as e:
        result = {"spec": "", "research": "", "final": f"CRASHED: {type(e).__name__}: {str(e)[:200]}",
                  "tool_calls": [], "review": {"approved": False}, "path": "crashed"}
    return result, round(time.time() - start)


def main():
    out = ["# Sample results – CrewAI vs LangGraph", "",
           "Same 3 roles, same model, same PDF search, same requests.", ""]
    summary = ["| Request | Framework | Time (s) | Searches | Result |", "|---|---|---|---|---|"]

    for i, request in enumerate(REQUESTS, start=1):
        print(f"Request {i}: CrewAI...")
        crew, crew_secs = timed(crew_app.run, request)
        print(f"Request {i}: LangGraph...")
        graph, graph_secs = timed(graph_app.run, request)

        crew_verdict = "APPROVED" if "APPROVED" in crew["final"].upper() and "NEEDS WORK" not in crew["final"].upper() else "NEEDS WORK"
        graph_verdict = "approved" if graph["review"]["approved"] else "needs work"
        n_graph_searches = sum(int(s.split("(")[1].split()[0]) for s in graph["path"].split(" -> ")
                               if s.startswith("researcher("))

        summary.append(f"| {i} | CrewAI | {crew_secs} | {len(crew['tool_calls'])} | {crew_verdict} |")
        summary.append(f"| {i} | LangGraph | {graph_secs} | {n_graph_searches} | {graph_verdict} |")

        out += [f"## Request {i}", "", f"> {request}", "",
                "### CrewAI", "", f"Searches the Researcher chose: `{crew['tool_calls']}`", "",
                "**Spec**", "", crew["spec"], "", "**Final**", "", crew["final"], "",
                "### LangGraph", "", f"Path: `{graph['path']}`", "",
                "**Spec**", "", "```", str(graph["spec"]), "```", "",
                "**Final**", "", graph["final"], "",
                f"**Review:** `{graph['review']}`", ""]

    text = "\n".join(out[:4] + ["## Summary", ""] + summary + [""] + out[4:])
    with open("SAMPLE_RESULTS.md", "w") as f:
        f.write(text)
    print("\n".join(summary))
    print("saved SAMPLE_RESULTS.md")


if __name__ == "__main__":
    main()