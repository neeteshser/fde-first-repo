# Day 15 – MCP fundamentals

MCP (Model Context Protocol) is one standard way for an AI app to talk to outside tools and data.
Write a server once, and any MCP host (Claude Code, Claude Desktop, Cursor, your own script) can use it.

## Architecture

```
HOST (the AI app: Claude Code, Cursor, my script)
 └── CLIENT  (one per server, lives inside the host)
        │   JSON-RPC messages over stdio (or HTTP)
        ▼
     SERVER  (exposes tools, resources, prompts)
        │
        ▼
     the real system: files, DB, API ...
```

| Server feature | What it is | Who uses it | Client call |
|---|---|---|---|
| Tool | a function that does something | the model decides to call it | `list_tools`, `call_tool` |
| Resource | data to read, by URI | the app attaches it as context | `list_resources`, `read_resource` |
| Prompt | a reusable prompt template | the user picks it (like a slash command) | `list_prompts`, `get_prompt` |

The conversation every time: `initialize` (handshake, swap capabilities) → `list_*` (discover) → `call_tool` / `read_resource` / `get_prompt` (use).

## Setup notes

- The MCP Python SDK needs Python 3.10 or newer. The repo's main `.venv` is 3.9, so this folder gets its own `.venv` (Python 3.12).
- The SDK is **mcp 2.x**. Most tutorials online are v1 and use `FastMCP`. In v2 it's `from mcp.server.mcpserver import MCPServer`.
- The trusted sample server is the official reference server `@modelcontextprotocol/server-everything`, run with `npx`. It shows every MCP feature and has no real side effects.

## Steps

| Step | File | What |
|---|---|---|
| 1 | terminal | make the 3.12 venv, install `mcp` |
| 2 | `client.py` | Python client → official `server-everything`: discover + call tools |
| 3 | `notes_server.py` | my own small server: 1 tool, resources, 1 prompt, over my day notes |
| 4 | `client.py` | point the client at my server too, save `SAMPLE_RESULTS.md` |
| 5 | Claude Code (optional) | add my server to a real host and use it in chat |
| 6 | `MCP_NOTES.md` | architecture note, diagram, setup, results, learnings |

## Safety

Only run servers you trust: an MCP server runs on your machine with your permissions.
`server-everything` has a `get-env` tool that prints environment variables, so don't call it
and paste the output anywhere.
