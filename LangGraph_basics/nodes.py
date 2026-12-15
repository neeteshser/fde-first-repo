from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq

from chunking import load_docs, recursive_chunks
from state import GraphState

load_dotenv()

THRESHOLD = 0.3
MAX_ATTEMPTS = 2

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

    prompt = f"""Answer the request using only the context. Cite pages like (page 3).
Goal: {req['goal']}
Constraints: {req['constraints']}
Format: {req['output_format']}
If part of the request is not in the context, say that part is not in the document.
{feedback}
Context:
{context}

Request: {state['question']}"""

    answer = llm.invoke(prompt).content
    attempt = state["attempts"] + 1
    return {"draft": answer, "attempts": attempt, "trace": [f"draft(attempt {attempt})"]}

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
    answer = state["draft"]

    if not state["validation"]["passed"]:
        answer += ("\n\n(Note: validation still found issues: "
                   + "; ".join(state["validation"]["issues"]) + ")")

    answer += f"\n\nSources: pages {', '.join(map(str, pages))}"
    return {"final_answer": answer, "trace": ["finalize"]}


def no_answer(state: GraphState) -> dict:
    return {
        "final_answer": "I don't have information about this in the document.",
        "trace": ["no_answer"],
    }
    
            
    
if __name__ == "__main__":
    s = {"question": "Compare lexical and vector search in a table", "docs": []}
    for node in [intake, retrieve, draft, validate]:
        s.update(node(s))
        print(f"after {node.__name__}: trace so far -> {node.__name__}")

    print("\nvalidation:", {k: s["validation"][k] for k in ("passed", "issues", "missing_topics")})
    s.update(finalize(s))
    print("\n" + s["final_answer"])