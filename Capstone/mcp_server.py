"""Day 16 MCP server, now serving the CXone knowledge base: document search (RAG) and checklists. Read-only."""
import json
import logging
from pathlib import Path
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

import rag
from config import settings

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
CHECKLISTS = json.loads((Path(settings.knowledge_dir) / "checklists.json").read_text())
Topic = Literal["ivr", "routing", "callback", "compliance", "integrations", "go_live"]

logging.getLogger("reliability").setLevel(logging.WARNING)   # keep stderr quiet
rag.search("warm up", 1)          # load the embedding model at startup, not on the first request
mcp = MCPServer("cxone-docs-and-checklists")


@mcp.tool(annotations=READ_ONLY)
def search_documents(
    query: Annotated[str, Field(min_length=3, max_length=200, description="What to look for")],
    top_k: Annotated[int, Field(ge=1, le=6, description="How many sections to return")] = 4,
) -> str:
    """Hybrid search (vector + keyword) over the CXone implementation notes.
    Returns a JSON list of sections: id, doc, section, score, text."""
    if not rag.words(query):
        raise ToolError("Query has no searchable words.")
    return json.dumps(rag.search(query, top_k))


@mcp.tool(annotations=READ_ONLY)
def get_checklist(
    topic: Annotated[Topic, Field(description="Which implementation checklist")],
    level: Annotated[Literal["basic", "advanced", "all"], Field(description="Filter by level")] = "all",
) -> str:
    """Return an implementation checklist as JSON: topic, title, items."""
    data = CHECKLISTS[topic]
    items = [i["step"] for i in data["items"] if level == "all" or i["level"] == level]
    return json.dumps({"topic": topic, "title": data["title"], "items": items})


if __name__ == "__main__":
    mcp.run()
