import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# how to START the server: the client launches it as a child process
EVERYTHING = StdioServerParameters(
    command="npx",
    args=["-y", "@modelcontextprotocol/server-everything@2.4.1"],
)


async def explore(server, tool_calls, resource_uri, prompt_call):
    async with stdio_client(server) as (read, write):          # pipes to the server
        async with ClientSession(read, write) as session:      # the MCP client
            # 1. handshake
            init = await session.initialize()
            print(f"Connected to: {init.server_info.name}")

            # 2. discover
            tools = (await session.list_tools()).tools
            print(f"\nTOOLS ({len(tools)})")
            for t in tools:
                print(f" - {t.name}: {(t.description or '')[:60]}")

            resources = (await session.list_resources()).resources
            templates = (await session.list_resource_templates()).resource_templates
            print(f"\nRESOURCES ({len(resources)} fixed, {len(templates)} templates)")
            for r in resources[:5]:
                print(f" - {r.uri}")
            for t in templates:
                print(f" - {t.uri_template}  (template)")

            prompts = (await session.list_prompts()).prompts
            print(f"\nPROMPTS ({len(prompts)})")
            for p in prompts:
                print(f" - {p.name}  args={[a.name for a in (p.arguments or [])]}")

            # 3. use
            print("\nTOOL CALLS")
            for name, args in tool_calls:
                result = await session.call_tool(name, args)
                text = result.content[0].text if result.content else ""
                print(f" - {name}({args}) -> error={result.is_error} | {text[:150]}")

            res = await session.read_resource(resource_uri)
            print(f"\nREAD RESOURCE {resource_uri}\n{res.contents[0].text[:200]}")

            name, args = prompt_call
            prompt = await session.get_prompt(name, args)
            print(f"\nGET PROMPT {name}({args})")
            for m in prompt.messages:
                print(f" [{m.role}] {m.content.text}")


import sys
from contextlib import redirect_stdout
from io import StringIO

# my own server: same client, only the launch command changes
NOTES_SERVER = StdioServerParameters(command=sys.executable, args=["notes_server.py"])


async def main():
    print("# MCP sample results\n")

    print("## 1. Official sample server (server-everything)\n```")
    await explore(
        EVERYTHING,
        tool_calls=[("echo", {"message": "hello mcp"}),
                    ("get-sum", {"a": 2, "b": 3}),
                    ("get-sum", {"a": 2})],
        resource_uri="demo://resource/static/document/architecture.md",
        prompt_call=("args-prompt", {"city": "Pune", "state": "MH"}),
    )
    print("```\n")

    print("## 2. My server (notes_server.py)\n```")
    await explore(
        NOTES_SERVER,
        tool_calls=[("search_notes", {"keyword": "ollama"}),
                    ("search_notes", {"keyword": "kubernetes"}),
                    ("search_notes", {})],
        resource_uri="notes://hitl",
        prompt_call=("summarize_note", {"name": "rag"}),
    )
    print("```")


if __name__ == "__main__":
    buffer = StringIO()
    with redirect_stdout(buffer):
        asyncio.run(main())
    output = buffer.getvalue()

    print(output)
    with open("SAMPLE_RESULTS.md", "w") as f:
        f.write(output)
    print("saved SAMPLE_RESULTS.md")