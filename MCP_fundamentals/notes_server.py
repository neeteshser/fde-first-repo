from pathlib import Path
from mcp.server.mcpserver import MCPServer

REPO = Path(__file__).resolve().parent.parent
NOTES = {
    "rag": REPO / "RAG_v1/BENCHMARK_NOTES.md",
    "agent": REPO / "Agent_foundations/AGENT_NOTES.md",
    "langgraph": REPO / "LangGraph_basics/WORKFLOW_NOTES.md",
    "hitl": REPO / "Human_approval/HITL_NOTES.md",
}

mcp = MCPServer("learning-notes")


# TOOL: an action the model can choose to call
@mcp.tool()
def search_notes(keyword: str) -> str:
    """Search my day notes for a keyword. Returns matching lines with the note name."""
    hits = []
    for name, path in NOTES.items():
        for line in path.read_text().splitlines():
            if keyword.lower() in line.lower():
                hits.append(f"[{name}] {line.strip()}")
    return "\n".join(hits) or f"No notes mention '{keyword}'."


# RESOURCE (fixed URI): data the app can read
@mcp.resource("notes://index")
def list_notes() -> str:
    """Which notes exist."""
    return "\n".join(f"notes://{name} -> {path.parent.name}" for name, path in NOTES.items())


# RESOURCE TEMPLATE: {name} is filled in by the client
@mcp.resource("notes://{name}")
def get_note(name: str) -> str:
    """Full text of one day's notes: rag, agent, langgraph or hitl."""
    if name not in NOTES:
        return f"Unknown note. Pick one of: {', '.join(NOTES)}"
    return NOTES[name].read_text()


# PROMPT: a reusable template the user can pick
@mcp.prompt()
def summarize_note(name: str) -> str:
    """Summarize one day's notes in 3 bullets."""
    return f"Read the resource notes://{name} and summarize it in 3 short bullets for a beginner."


if __name__ == "__main__":
    mcp.run()          # stdio by default