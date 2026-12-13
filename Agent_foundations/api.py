from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
from pathlib import Path
from agent import run_agent

app = FastAPI(title="Search Agent API")
LOG_FILE = Path("SAMPLE_OUTPUTS.md")


def save_to_log(question, result):
    if not LOG_FILE.exists():
        LOG_FILE.write_text("# Sample queries and responses\n\n")

    lines = [
        f"## {question}\n",
        f"*{datetime.now():%Y-%m-%d %H:%M}*\n",
        f"**Searches:** {result.searches or 'none'}  ",
        f"**Pages retrieved:** {result.sources or 'none'}  ",
        f"**Steps:** {result.steps}\n",
    ]
    if result.requirements:
        lines.append(f"**Parsed requirements:** `{result.requirements}`\n")
    lines.append(f"**Answer:**\n\n{result.answer}\n\n---\n\n")

    with LOG_FILE.open("a") as f:
        f.write("\n".join(lines))

class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    steps: int
    searches: List[str]
    sources: List[int]
    requirements: Optional[dict] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question is empty")

    answer, state = run_agent(question, verbose=False)

    result = AskResponse(
        answer=answer,
        steps=state["steps"],
        searches=state["searches"],
        sources=sorted(state["sources"]),
        requirements=state["requirements"],
    )
    save_to_log(question, result)
    return result