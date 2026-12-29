"""UI/API contract: the request and response shapes the frontend and the backend agree on."""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from config import settings

Status = Literal["complete", "needs_review", "fallback", "out_of_scope"]


# ---------- requests ----------
class PlanRequest(BaseModel, extra="forbid", str_strip_whitespace=True):
    requirement: str = Field(min_length=10, max_length=settings.max_requirement_chars,
                             description="Business requirement, or a follow-up in an existing session",
                             examples=["Bank wants an English + Spanish IVR with callback when wait > 5 min"])
    session_id: Optional[str] = Field(None, pattern=r"^ses-[0-9a-f]{12}$",
                                      description="Leave empty to start a new session")
    customer: Optional[str] = Field(None, max_length=100)
    simulate: Optional[dict] = Field(None, description='dev only: fault injection, e.g. {"llm": ["quota"]}')


# ---------- response parts ----------
class Requirements(BaseModel):
    summary: str
    channels: List[str]
    languages: List[str]
    features: List[str]
    integrations: List[str]
    compliance: List[str]
    open_questions: List[str]


class PlanStep(BaseModel):
    title: str
    cxone_feature: str
    details: str
    citations: List[str] = Field(description="Source ids, e.g. 'queue_callback#1'")


class Source(BaseModel):
    id: str
    doc: str
    section: str
    score: float


class Checklist(BaseModel):
    topic: str
    title: str
    items: List[str]


class PlanResponse(BaseModel):
    session_id: str
    request_id: str
    turn: int = Field(description="1 for the first request in a session, 2 for the first follow-up, ...")
    status: Status
    requirements: Optional[Requirements] = None
    summary: str
    steps: List[PlanStep]
    risks: List[str]
    checklists: List[Checklist]
    sources: List[Source]
    warnings: List[str] = Field(description="Problems handled, e.g. 'mcp unavailable: used local search'")
    seconds: float
    trace: Optional[List[str]] = None            # dev only


class Turn(BaseModel):
    turn: int
    requirement: str
    status: str
    summary: str


class SessionView(BaseModel):
    session_id: str
    turns: List[Turn]
    requirements: Optional[Requirements] = None


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody
