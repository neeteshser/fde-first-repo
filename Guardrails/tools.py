"""Steps 3-5: the agent's tools, an allowlist, read-only enforcement and least privilege."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Callable, Literal, Optional

from pydantic import BaseModel, Field
from pypdf import PdfReader

KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"

# data is loaded once and frozen: even a buggy tool can't change it
PAGES = tuple(MappingProxyType({"file": p.name, "page": i, "text": " ".join((pg.extract_text() or "").split())})
              for p in sorted(KNOWLEDGE.glob("*.pdf")) for i, pg in enumerate(PdfReader(p).pages, start=1))
CHECKLISTS = MappingProxyType(json.loads((KNOWLEDGE / "checklists.json").read_text()))
GLOSSARY = MappingProxyType({
    "bm25": "A lexical ranking function that scores documents by term frequency and rarity.",
    "rrf": "Reciprocal Rank Fusion: merges ranked lists by summing 1/(k + rank).",
    "hnsw": "Hierarchical Navigable Small World graph, an approximate nearest-neighbour index.",
    "embedding": "A vector of numbers that represents the meaning of a text.",
})

# least privilege: which checklists each role may read
CHECKLIST_ACCESS = {"rag": "public", "agent": "public", "mcp_server": "internal", "human_approval": "internal"}
ROLE_LEVELS = {"viewer": {"public"}, "engineer": {"public", "internal"}}


# ---------- argument schemas (validated before a tool runs) ----------
class SearchArgs(BaseModel, extra="forbid"):
    query: str = Field(min_length=3, max_length=200)
    top_k: int = Field(default=3, ge=1, le=5)


class ChecklistArgs(BaseModel, extra="forbid"):
    topic: Literal["rag", "agent", "mcp_server", "human_approval"]
    level: Literal["basic", "advanced", "all"] = "all"


class LookupArgs(BaseModel, extra="forbid"):
    term: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9 -]+$")


class WriteArgs(BaseModel):
    target: str = ""


# ---------- read tools ----------
def search_documents(user, query, top_k=3):
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
    scored = sorted(((sum(w in p["text"].lower() for w in words), p) for p in PAGES),
                    key=lambda x: -x[0])
    return [f"[{p['file']} p{p['page']}] {p['text'][:300]}" for s, p in scored[:top_k] if s]


def get_checklist(user, topic, level="all"):
    if CHECKLIST_ACCESS[topic] not in ROLE_LEVELS[user.role]:
        raise PermissionError(f"role '{user.role}' may not read the '{topic}' checklist")
    data = CHECKLISTS[topic]
    return [i["step"] for i in data["items"] if level == "all" or i["level"] == level]


def lookup_term(user, term):
    return GLOSSARY.get(term.lower().strip(), f"'{term}' is not in the glossary.")


def _never(user, **kwargs):
    raise RuntimeError("write tools must never run")


@dataclass(frozen=True)
class Tool:
    name: str
    fn: Callable
    access: Literal["read", "write"]
    args: type
    roles: frozenset = field(default_factory=lambda: frozenset({"viewer", "engineer"}))


REGISTRY = {t.name: t for t in [
    Tool("search_documents", search_documents, "read", SearchArgs),
    Tool("get_checklist", get_checklist, "read", ChecklistArgs),
    Tool("lookup_term", lookup_term, "read", LookupArgs),
    # these exist in the wider system, so an LLM might ask for them, but the agent must never get them
    Tool("update_checklist", _never, "write", WriteArgs, frozenset({"engineer"})),
    Tool("delete_document", _never, "write", WriteArgs, frozenset({"engineer"})),
    Tool("send_email", _never, "write", WriteArgs, frozenset({"engineer"})),
]}

# step 3: the allowlist -- per agent, only these tools
AGENT_ALLOWLIST = {"researcher": frozenset({"search_documents", "get_checklist", "lookup_term"})}