import asyncio
import hashlib
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(command=sys.executable, args=["server.py"])
KNOWLEDGE = Path("knowledge")

# (id, tool, arguments, expect_error)
CASES = [
    ("T1",  "search_documents", {"query": "how does vector search work"}, False),
    ("T2",  "search_documents", {"query": "semantic search", "top_k": 1}, False),
    ("T3",  "search_documents", {"query": "pizza recipe"},                False),  # no match, not an error
    ("T4",  "search_documents", {},                                       True),   # missing query
    ("T5",  "search_documents", {"query": "ab"},                          True),   # too short
    ("T6",  "search_documents", {"query": "vector", "top_k": 9},          True),   # top_k > 5
    ("T7",  "search_documents", {"query": "the and of"},                  True),   # only stop words
    ("T8",  "get_checklist",    {"topic": "rag", "level": "basic"},       False),
    ("T9",  "get_checklist",    {"topic": "mcp_server", "focus": "read"}, False),
    ("T10", "get_checklist",    {"topic": "cooking"},                     True),   # not in enum
    ("T11", "get_checklist",    {"topic": "rag", "focus": "kubernetes"},  True),   # focus matches nothing
    ("T12", "delete_file",      {"path": "knowledge/checklists.json"},    True),   # tool doesn't exist
]


def fingerprint() -> dict:
    """md5 of every knowledge file, to prove the tools changed nothing."""
    return {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(KNOWLEDGE.iterdir())}


async def main():
    out = ["# Test results – docs-and-checklists MCP server", ""]
    before = fingerprint()

    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            out += [f"Connected to `{init.server_info.name}`", "", "## Discovered tools", ""]

            for t in (await session.list_tools()).tools:
                out += [f"### {t.name}", "", t.description.strip(), "",
                        f"readOnlyHint: {t.annotations.read_only_hint}", "",
                        "```json", str(t.input_schema), "```", ""]

            out += ["## Test cases", "",
                    "| ID | Tool | Arguments | Expected | Got | Pass |",
                    "|---|---|---|---|---|---|"]
            details, passed = [], 0

            for cid, tool, args, expect_error in CASES:
                result = await session.call_tool(tool, args)
                text = result.content[0].text if result.content else ""
                ok = result.is_error == expect_error
                passed += ok
                exp = "error" if expect_error else "ok"
                got = "error" if result.is_error else "ok"
                out.append(f"| {cid} | {tool} | `{args}` | {exp} | {got} | {'✅' if ok else '❌'} |")
                details += [f"**{cid}** `{tool}({args})`", "", "```", text[:500], "```", ""]

    unchanged = before == fingerprint()
    out += ["", f"**{passed}/{len(CASES)} passed**", "",
            f"**Read-only check:** knowledge files unchanged after all calls: {unchanged}", "",
            "## Responses", ""] + details

    Path("TEST_RESULTS.md").write_text("\n".join(out))
    print(f"{passed}/{len(CASES)} passed, files unchanged: {unchanged}")
    print("saved TEST_RESULTS.md")


if __name__ == "__main__":
    asyncio.run(main())