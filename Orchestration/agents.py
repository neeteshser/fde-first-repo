import time
from typing import List, Literal

from pydantic import BaseModel, Field

from tools import llm, METHOD, with_timeout, vector_search, keyword_search

TIMEOUT = 45  # seconds per LLM call


# ---------- structured outputs ----------
class Spec(BaseModel):
    request_type: Literal["design", "question", "off_topic"] = Field(
        description="design = wants implementation recommendations; "
                    "question = wants a factual answer; off_topic = not about search technology")
    objectives: List[str] = Field(description="key objectives the user stated")
    constraints: List[str] = Field(description="limits the user stated, empty if none")
    topics: List[str] = Field(description="2-3 short search queries to look up, empty if off_topic")


class Design(BaseModel):
    solution: str = Field(description="the recommendations or answer, citing (page N)")
    covered: List[str] = Field(description="objectives covered by the references")
    missing_topics: List[str] = Field(
        description="short search queries for objectives the references don't cover, empty if none")


def structured(model, prompt):
    # small models sometimes return None -> retry up to 3 times
    for _ in range(3):
        result = llm.with_structured_output(model, method=METHOD).invoke(prompt)
        if result is not None:
            return result
    raise ValueError(f"no {model.__name__} returned")


# ---------- stage 1: requirement analysis ----------
def analyst(state):
    spec = with_timeout(structured, TIMEOUT, Spec,
        "You are a Requirement Analyst for a search-technology knowledge base. "
        "Classify the request and write a spec. "
        "Only include objectives and constraints the user actually stated.\n\n"
        "Request: " + state["request"])
    return {"spec": spec.model_dump(),
            "queries": spec.topics or [state["request"]],
            "trace": [f"analyst({spec.request_type})"]}


# ---------- stage 2: knowledge retrieval (main + fallback) ----------
def _gather(state, search):
    refs = list(state.get("references", []))
    seen = {r["text"] for r in refs}
    for q in state["queries"]:
        for r in search(q):
            if r["text"] not in seen:      # no duplicate references
                seen.add(r["text"])
                refs.append(r)
    return {"references": refs,
            "queries": [],                  # searched -> clear
            "retrieval_rounds": state.get("retrieval_rounds", 0) + 1}


def retriever(state):
    if state.get("demo") == "retriever_error":
        raise ConnectionError("Demo: vector store unavailable")
    out = _gather(state, vector_search)
    out["trace"] = [f"retriever(vector, {len(out['references'])} refs)"]
    return out


def retriever_fallback(state):
    out = _gather(state, keyword_search)
    out["trace"] = [f"retriever_fallback(keyword, {len(out['references'])} refs)"]
    return out


# ---------- stage 3: solution design ----------
def designer(state):
    if state.get("demo") == "designer_timeout":
        with_timeout(time.sleep, 2, 5)     # pretend the LLM hangs: 5s job, 2s limit

    spec = state["spec"]
    refs = state["references"]
    ctx = "\n\n".join(f"[page {r['page']}] {r['text']}" for r in refs)
    task = ("Write 3-5 numbered implementation recommendations" if spec["request_type"] == "design"
            else "Answer the question in a short paragraph")

    d = with_timeout(structured, TIMEOUT, Design,
        f"You are a Solution Designer. {task} using ONLY the references. Cite (page N) for every point. "
        "If an objective or constraint is not covered by the references, say so and add a "
        "search query for it to missing_topics.\n\n"
        f"Spec: {spec}\n\nReferences:\n{ctx}")

    design = d.model_dump()
    design["refs_used"] = len(refs)        # supervisor uses this to avoid useless redesigns
    return {"design": design,
            "queries": d.missing_topics,   # gaps -> supervisor may send back to retriever
            "trace": [f"designer({len(d.missing_topics)} gaps)"]}