"""Keeps one MCP session open to mcp_server.py (stdio) and lets sync code call its tools."""
import asyncio
import json
import os
import sys
import threading
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import reliability as rel
from config import settings

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")
MODEL_CACHE = os.path.expanduser("~/.cache/huggingface/hub/models--" + settings.embed_model.replace("/", "--"))


class MCPTools:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()   # MCP is async; it lives here
        self.session = None
        self.tools = []
        self._stack = None

    def _run(self, coro, timeout):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    @staticmethod
    def _env():
        """Model already downloaded? Then skip the slow online check with Hugging Face."""
        return {**os.environ, **({"HF_HUB_OFFLINE": "1"} if os.path.isdir(MODEL_CACHE) else {})}

    async def _start(self):
        self._stack = AsyncExitStack()
        params = StdioServerParameters(command=sys.executable, args=[SERVER],
                                       cwd=os.path.dirname(SERVER),
                                       env=self._env())
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self.session = await self._stack.enter_async_context(ClientSession(read, write))
        await self.session.initialize()
        self.tools = [t.name for t in (await self.session.list_tools()).tools]

    def start(self, timeout=300):
        """Start the server process. On failure the app keeps running without MCP (local fallback)."""
        try:
            self._run(self._start(), timeout)
            rel.event("mcp_connected", tools=self.tools)
        except Exception as e:
            self.session = None
            rel.event("mcp_start_failed", message=rel.safe_message(e))
        return self.up

    @property
    def up(self):
        return self.session is not None

    def _call_once(self, name, args):
        if not self.up:
            raise ConnectionError("MCP server not connected")
        result = self._run(self.session.call_tool(name, args), settings.mcp_timeout)
        text = result.content[0].text if result.content else ""
        if result.is_error:                              # bad arguments: retrying won't help
            raise rel.BadRequest(f"tool error: {text[:200]}")
        return json.loads(text)

    def call(self, name, **args):
        """Tool call with timeout and retry (reliability.call)."""
        if not self.up:                                  # no server: fail fast, the caller falls back
            raise rel.Unavailable("MCP server not connected")
        return rel.call("mcp", self._call_once, name, args)

    def stop(self):
        if self._stack:
            try:
                self._run(self._stack.aclose(), 10)
            except Exception:
                pass
        self.session = None


rel.TIMEOUTS["mcp"] = settings.mcp_timeout + 2
mcp_tools = MCPTools()
