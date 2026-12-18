import json
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field
from pypdf import PdfReader
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"

# tells the host: this tool only reads, never changes anything
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                            idempotentHint=True, openWorldHint=False)

STOP_WORDS = {"the", "a", "an", "is", "of", "and", "or", "to", "in", "for", "what",
              "how", "does", "do", "with", "on", "are", "it", "be", "can"}


def load_pages() -> list:
    """Read every PDF in knowledge/ once, at startup."""
    pages = []
    for pdf in sorted(KNOWLEDGE.glob("*.pdf")):
        for i, page in enumerate(PdfReader(pdf).pages, start=1):
            text = " ".join((page.extract_text() or "").split())
            if text:
                pages.append({"file": pdf.name, "page": i, "text": text})
    return pages


PAGES = load_pages()
CHECKLISTS = json.loads((KNOWLEDGE / "checklists.json").read_text())

mcp = MCPServer("docs-and-checklists")


@mcp.tool(annotations=READ_ONLY)
def search_documents(
    query: Annotated[str, Field(min_length=3, max_length=200,
                                description="What to look for, e.g. 'how does vector search work'")],
    top_k: Annotated[int, Field(ge=1, le=5, description="How many passages to return (1-5)")] = 3,
) -> str:
    """Search the local knowledge base (PDF documents) and return the most
    relevant passages with file and page number. Read-only."""
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP_WORDS]
    if not words:
        raise ToolError("Query has no searchable words. Try something like 'semantic search'.")

    scored = []
    for p in PAGES:
        text = p["text"].lower()
        matched = sum(1 for w in words if w in text)        # how many query words appear
        count = sum(text.count(w) for w in words)           # how often
        if matched:
            scored.append(((matched, count), p))

    if not scored:
        return f"No passages found for '{query}'."

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for (matched, count), p in scored[:top_k]:
        text = p["text"]
        pos = min(text.lower().find(w) for w in words if w in text.lower())
        start = max(0, pos - 150)
        results.append(f"[{p['file']} page {p['page']}, {matched}/{len(words)} words, {count} hits]\n"
                       f"...{text[start:start + 400]}...")
    return "\n\n".join(results)

@mcp.tool(annotations=READ_ONLY)
def get_checklist(
    topic: Annotated[Literal["rag", "agent", "mcp_server", "human_approval"],
                     Field(description="Which checklist to return")],
    level: Annotated[Literal["basic", "advanced", "all"],
                     Field(description="Only basic items, only advanced, or all")] = "all",
    focus: Annotated[str, Field(max_length=50,
                                description="Optional word to filter items, e.g. 'threshold'")] = "",
) -> str:
    """Return a checklist for a topic, filtered by level and an optional focus word.
    Read-only: the checklist source is never changed."""
    data = CHECKLISTS[topic]
    items = [i for i in data["items"] if level == "all" or i["level"] == level]

    focus = focus.strip().lower()
    if focus:
        items = [i for i in items if focus in i["step"].lower()]
        if not items:
            raise ToolError(f"No {level} items in the '{topic}' checklist mention '{focus}'. "
                            "Try another word or leave focus empty.")

    lines = [f"{data['title']} ({level}, {len(items)} items)"]
    lines += [f"[ ] {i['step']}" for i in items]
    return "\n".join(lines)

if __name__ == "__main__":
    mcp.run()