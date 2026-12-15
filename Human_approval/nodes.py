from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langgraph.types import interrupt
from chunking import load_docs, recursive_chunks
from state import GraphState

load_dotenv()

THRESHOLD = 0.3
MAX_ATTEMPTS = 2
MAX_REVIEWS = 3    # human can send it back at most 3 times
MAX_ERRORS = 2     # LLM failures allowed before we give up

# llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=10)
USE_OLLAMA = True   # True = local llama3.2 (no limits), False = Groq

if USE_OLLAMA:
    from langchain_ollama import ChatOllama
    llm = ChatOllama(model="llama3.2", temperature=0)
else:
    llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=10)

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
store = Chroma.from_documents(
    documents=recursive_chunks(load_docs()),
    embedding=embeddings,
    collection_name="langgraph-docs",
    collection_metadata={"hnsw:space": "cosine"},
)

class Requirements(BaseModel):
    goal: str = Field(description="what the user wants, one sentence")
    topics: List[str] = Field(description="each separate thing to look up")
    constraints: List[str] = Field(description="limits like length, audience, level")
    output_format: str = Field(description="format asked for, or 'short paragraph'")


class Validation(BaseModel):
    grounded: bool = Field(description="every claim is supported by the context")
    complete: bool = Field(description="every topic and requirement is covered")
    follows_format: bool = Field(description="answer uses the requested format")
    issues: List[str] = Field(description="what is wrong, empty if nothing")
    missing_topics: List[str] = Field(description="topics that need more searching, empty if none")

intake_llm = llm.with_structured_output(Requirements).with_retry(stop_after_attempt=3)
validate_llm = llm.with_structured_output(Validation).with_retry(stop_after_attempt=3)

def intake(state: GraphState) -> dict:
    req = intake_llm.invoke(
        "Read the user's request and fill in the fields.\n"
        "Only list constraints the user actually said. If they said none, return an empty list.\n\n"
        f"User request:\n{state['question']}"
    )
    return {
        "requirements": req.model_dump(),
        "queries": req.topics or [state["question"]],
        "docs": [],
        "attempts": 0,
        "review_rounds": 0,
        "human_feedback": "",
        "error": "",
        "error_count": 0,
        "trace": ["intake"],
    }
    
def retrieve(state: GraphState) -> dict:
    docs = list(state["docs"])
    seen = {d["content"] for d in docs}

    for q in state["queries"]:
        for doc, score in store.similarity_search_with_relevance_scores(q, k=3):
            if score >= THRESHOLD and doc.page_content not in seen:
                seen.add(doc.page_content)
                docs.append({
                    "page": doc.metadata["page"] + 1,
                    "score": round(score, 3),
                    "content": " ".join(doc.page_content.split()),
                })

    return {
        "docs": docs,
        "trace": [f"retrieve({len(state['queries'])} queries, {len(docs)} docs)"],
    }    

def draft(state: GraphState) -> dict:
    req = state["requirements"]
    context = "\n\n".join(f"[page {d['page']}]\n{d['content']}" for d in state["docs"])

    feedback = ""
    if state.get("validation") and state["validation"].get("issues"):
        feedback = ("\nYour previous draft had these problems, fix them:\n- "
                    + "\n- ".join(state["validation"]["issues"]))
    if state.get("human_feedback"):
        feedback += (f"\nThe human reviewer said: {state['human_feedback']}\n"
                     "Change the recommendation to follow this.")
        
    prompt = f"""Write implementation recommendations for the request using only the context.
Give 3 to 6 numbered steps. Every step must come from the context: do not add
general steps the context does not mention (like testing, deployment or UI). Cite pages like (page 3).
Goal: {req['goal']}
Constraints: {req['constraints']}
Format: {req['output_format']}
If part of the request is not in the context, say that part is not in the document.
{feedback}
Context:
{context}

Request: {state['question']}"""

    try:
        if state.get("demo_error_once") and state.get("error_count", 0) == 0:
            raise RuntimeError("Demo: fake LLM timeout")
        answer = llm.invoke(prompt).content
    except Exception as e:
        return {"error": str(e),
                "error_count": state.get("error_count", 0) + 1,
                "trace": ["draft(error)"]}

    attempt = state["attempts"] + 1
    return {"draft": answer, "attempts": attempt, "error": "",
            "trace": [f"draft(attempt {attempt})"]}


VALIDATE_PROMPT = """You are checking a draft answer. Be fair, not picky.

Fail ONLY for real problems:
- grounded = false if the draft states something that is NOT in the context
- complete = false if a topic the user asked about is not addressed at all
- follows_format = false if the user asked for a format and the draft ignores it
Saying a topic "is not in the document" counts as addressing it.
Do NOT fail for missing extra details, style, or page references.

Requirements: {req}

Context:
{ctx}

Draft:
{draft}"""


def validate(state: GraphState) -> dict:
    context = "\n\n".join(f"[page {d['page']}]\n{d['content']}" for d in state["docs"])
    v = validate_llm.invoke(VALIDATE_PROMPT.format(
        req=state["requirements"], ctx=context, draft=state["draft"]))

    result = v.model_dump()
    result["passed"] = v.grounded and v.complete and v.follows_format

    if state.get("demo_fail_once") and state["attempts"] == 1:
        result["passed"] = False
        result["issues"] = ["Demo: forced failure to test the retry route. Make the answer shorter."]

    return {
        "validation": result,
        "queries": v.missing_topics,
        "trace": [f"validate({'pass' if result['passed'] else 'fail'})"],
    }
    
def finalize(state: GraphState) -> dict:
    pages = sorted({d["page"] for d in state["docs"]})
    answer = "APPROVED RECOMMENDATIONS\n\n" + state["draft"]

    if not state["validation"]["passed"]:
        answer += ("\n\n(Note: validation still found issues: "
                   + "; ".join(state["validation"]["issues"]) + ")")

    answer += f"\n\nSources: pages {', '.join(map(str, pages))}"
    return {"final_answer": answer, "status": "approved", "trace": ["finalize"]}

def human_review(state: GraphState) -> dict:
    # the graph PAUSES here. On resume, `decision` = what Command(resume=...) sent.
    decision = interrupt({
        "recommendation": state["draft"],
        "validation_issues": state["validation"].get("issues", []),
        "round": state["review_rounds"] + 1,
        "options": ["approve", "reject", "changes"],
    })

    action = str(decision.get("action", "")).strip().lower()
    if action not in ("approve", "reject", "changes"):
        return {"human_action": "invalid",
                "trace": [f"human_review(invalid: {action!r})"]}

    return {
        "human_action": action,
        "human_feedback": decision.get("feedback", ""),
        "review_rounds": state["review_rounds"] + 1,
        "attempts": 0,
        "trace": [f"human_review({action})"],
    }


def handle_error(state: GraphState) -> dict:
    return {"trace": [f"handle_error({state['error_count']}/{MAX_ERRORS})"]}


def rejected(state: GraphState) -> dict:
    return {"final_answer": "Recommendation was rejected by the reviewer. Nothing was implemented.",
            "status": "rejected", "trace": ["rejected"]}


def failed(state: GraphState) -> dict:
    return {"final_answer": f"Workflow stopped after {state['error_count']} errors. "
                            f"Last error: {state['error']}",
            "status": "failed", "trace": ["failed"]}
    
def no_answer(state: GraphState) -> dict:
    return {
        "final_answer": "I don't have information about this in the document.",
        "status": "no_answer",
        "trace": ["no_answer"],
    }
