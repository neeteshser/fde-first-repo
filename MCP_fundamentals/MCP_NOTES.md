# MCP notes (day 15)

## Architecture

![MCP host, client and server](mcp.svg)

MCP is one standard way for an AI app to use outside tools and data. The host is the AI app (Claude Code, or my client.py). Inside it there's one client per server. The server exposes three things:

- tools: functions the model can call
- resources: data the app can read by URI, like `notes://hitl`
- prompts: ready-made prompt templates the user can pick

They talk in JSON-RPC. Every session goes the same way: initialize, then list what the server has, then use it.

## Setup

- The MCP Python SDK needs Python 3.10+, and the repo venv is 3.9, so this folder has its own .venv (Python 3.12, `mcp==2.3.0`).
- The trusted sample server is the official `@modelcontextprotocol/server-everything@2.4.1`, run with npx over stdio. It warns that it wants Node 24 (I have 22), but it runs fine.
- I also wrote my own server, notes_server.py. It's read-only over my day 11–14 notes, with 1 tool (search_notes), 2 resources (notes://index, notes://{name}) and 1 prompt (summarize_note).
- I added my server to Claude Code with `claude mcp add learning-notes -- <venv python> notes_server.py`, and `claude mcp list` showed it Connected.

## Sample results

Full output is in SAMPLE_RESULTS.md.

| Server | Call | Result |
|---|---|---|
| everything | echo("hello mcp") | Echo: hello mcp |
| everything | get-sum(2, 3) | The sum of 2 and 3 is 5. |
| everything | get-sum(2) | error=True, b is missing |
| mine | search_notes("ollama") | matching lines from my notes |
| mine | search_notes("kubernetes") | No notes mention 'kubernetes'. |
| mine | search_notes({}) | error=True, keyword is missing |

## What I learned

- The same client code worked on both servers. Only the launch command changed. That's the point of MCP: write a server once, and any host can use it.
- Nothing is hard-coded on the client side. It finds the tools at runtime with list_tools.
- The tool schema comes from my type hints and the description from the docstring, like @tool on day 12.
- Bad arguments come back as an error result, not a crash. Each server words its errors differently.
- A prompt only returns text. It doesn't call an LLM; the host does that.
- Over stdio, a print() in the server would break the messages.
- Local stdio servers need no login. Remote HTTP servers in my Claude Code list mostly need OAuth, and when one is down the others keep working.
- An MCP server runs with my permissions, so I only run ones I trust. server-everything even has a get-env tool that prints env variables.
- Most tutorials online are for mcp v1 (FastMCP). In v2 it's MCPServer.
