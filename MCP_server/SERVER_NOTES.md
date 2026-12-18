# MCP server notes (day 16)

## What I built

A local MCP server, `docs-and-checklists` (server.py), with two read-only tools:

| Tool | Inputs | Reads from |
|---|---|---|
| search_documents | query (3–200 chars), top_k (1–5, default 3) | knowledge/search_guide.pdf |
| get_checklist | topic (rag / agent / mcp_server / human_approval), level (basic / advanced / all), focus (optional word, max 50) | knowledge/checklists.json |

search_documents is plain keyword search. Pages that match more of the query words rank first, and it returns the file, page and a short passage. get_checklist picks the list by topic, then filters by level and focus.

## Setup

- Own .venv on Python 3.12, because the MCP SDK needs 3.10+.
- `pip install "mcp==2.3.0" "pypdf==6.21.4"`
- SDK v2 calls FastMCP `MCPServer`. Same decorators.
- Run it from a client over stdio: `python test_client.py`. On its own, `python server.py` just waits for input.
- Optional: `claude mcp add docs-and-checklists -- <venv python> <path>/server.py` to use it in Claude Code.

## Schemas and validation

The schema comes from the function signature. `Annotated[str, Field(min_length=3, description=...)]` turns into JSON Schema with limits, and `Literal[...]` turns into an enum. The docstring becomes the tool description.

Validation happens in two places:
- The SDK checks inputs against the schema before my code runs, for a missing query, a query that's too short, top_k over 5 or an unknown topic.
- Anything a schema can't express, I check myself and `raise ToolError`, for a query of only stop words or a focus word that matches nothing. The client gets `is_error=True` with my message, not a crash.

## Read-only

The tools only read files. The PDF and JSON are loaded once at startup, and nothing ever writes. Both tools are marked `readOnlyHint=True` so a host knows they're safe. The test takes an md5 of every knowledge file before and after all the calls, and they matched.

## Test results

12/12 passed (full output in TEST_RESULTS.md).

| ID | Case | Result |
|---|---|---|
| T1–T2 | normal searches | passages with page numbers |
| T3 | "pizza recipe" | No passages found (not an error) |
| T4–T6 | missing query, "ab", top_k=9 | rejected by the schema |
| T7 | "the and of" | my ToolError |
| T8–T9 | rag basic, mcp_server + "read" | filtered checklists |
| T10 | topic "cooking" | rejected by the enum |
| T11 | focus "kubernetes" | my ToolError with a hint |
| T12 | delete_file | Unknown tool |

## What I learned

- Good type hints and descriptions do most of the validation for free, and they also tell the model how to call the tool.
- Use ToolError for expected problems. Any other exception only shows the model "Error executing tool", which doesn't help it fix the call.
- "No results" is a normal answer, not an error.
- A client can only call the tools a server exposes, so keeping the server read-only is the real safety. readOnlyHint is only a label for the host.
- Keyword search is fast and easy to explain, but it put page 4 first for most queries because that page says "search" a lot. Embeddings would rank better.
- No print() in a stdio server.
