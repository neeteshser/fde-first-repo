import operator
from typing import Annotated, List, TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

import config
from knowledge import search

if config.USE_OLLAMA:
    from langchain_ollama import ChatOllama
    llm = ChatOllama(model=config.OLLAMA_MODEL, temperature=0)
    METHOD = "function_calling"
else:
    from langchain_groq import ChatGroq
    llm = ChatGroq(model=config.GROQ_MODEL, temperature=0, max_retries=5)
    METHOD = "json_schema"      # function_calling failed 3/3 on Groq in my test


def structured(model):
    return llm.with_structured_output(model, method=METHOD).with_retry(stop_after_attempt=3)

def ask(model, prompt):
    for _ in range(3):
        result = structured(model).invoke(prompt)
        if result is not None:
            return result
    raise ValueError(f"Model returned no {model.__name__} after 3 tries")

# ---------- what each agent hands off ----------
class Spec(BaseModel):
    goal: str = Field(description="what the user wants, one sentence")
    requirements: List[str] = Field(description="requirements the user actually stated")
    constraints: List[str] = Field(description="limits the user stated, empty if none")
    research_questions: List[str] = Field(description="2-3 short questions to look up")


class Review(BaseModel):
    approved: bool = Field(description="true if every requirement is covered and every claim is supported")
    issues: List[str] = Field(description="problems found, empty if none")
    missing: List[str] = Field(description="short search queries for gaps, empty if none")


# ---------- shared context ----------
class State(TypedDict):
    request: str
    spec: dict
    queries: List[str]
    findings: str
    recommendations: str
    review: dict
    rounds: int
    trace: Annotated[List[str], operator.add]


# ---------- agents = nodes ----------
def analyst(state: State) -> dict:
    spec = structured(Spec).invoke(
        "You are a Requirement Analyst. Turn the request into a spec. "
        "Only include requirements and constraints the user actually stated.\n\n"
        f"Request: {state['request']}")
    return {"spec": spec.model_dump(), "queries": spec.research_questions or [state["request"]],
            "findings": "", "rounds": 0, "trace": ["analyst"]}


def researcher(state: State) -> dict:
    # I decide the searches: exactly one per query, no more
    results = "\n\n".join(f"### {q}\n{search(q)}" for q in state["queries"])
    notes = llm.invoke(
        "You are a Researcher. For each question, summarize what the passages say, citing (page N). "
        "Use only the passages. If a question is not covered, say so.\n\n" + results).content
    return {"findings": (state["findings"] + "\n\n" + notes).strip(),
            "trace": [f"researcher({len(state['queries'])} searches)"]}


def reviewer(state: State) -> dict:
    recs = llm.invoke(
        "Write 3-5 numbered implementation recommendations for this spec using only the findings. "
        f"Cite (page N).\n\nSpec: {state['spec']}\n\nFindings:\n{state['findings']}").content
    review = structured(Review).invoke(
        "You are a strict but fair Reviewer. Check the recommendations against the spec and findings. "
        "If something is missing, put short search queries for it in 'missing'.\n\n"
        f"Spec: {state['spec']}\n\nFindings:\n{state['findings']}\n\nRecommendations:\n{recs}")
    verdict = "approved" if review.approved else "needs work"
    return {"recommendations": recs, "review": review.model_dump(),
            "queries": review.missing, "rounds": state["rounds"] + 1,
            "trace": [f"reviewer({verdict})"]}


# ---------- flow ----------
def route_after_review(state: State) -> str:
    if state["review"]["approved"] or state["rounds"] >= 2 or not state["review"]["missing"]:
        return END
    return "researcher"            # send gaps back for more research


builder = StateGraph(State)
builder.add_node("analyst", analyst)
builder.add_node("researcher", researcher)
builder.add_node("reviewer", reviewer)
builder.add_edge(START, "analyst")
builder.add_edge("analyst", "researcher")
builder.add_edge("researcher", "reviewer")
builder.add_conditional_edges("reviewer", route_after_review, ["researcher", END])
app = builder.compile()


def run(request: str) -> dict:
    r = app.invoke({"request": request})
    return {"spec": r["spec"], "research": r["findings"],
            "final": r["recommendations"], "review": r["review"], "path": " -> ".join(r["trace"])}


if __name__ == "__main__":
    r = run("We run an online store. Users search by exact product names and also by "
            "vague descriptions like 'shoes for rainy days'. Recommend a search approach.")
    print("PATH:", r["path"])
    print("\nSPEC:", r["spec"])
    print("\nFINAL:\n", r["final"])
    print("\nREVIEW:", r["review"])