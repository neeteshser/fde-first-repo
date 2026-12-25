"""The tool gate: every tool call the agent asks for passes these checks, in this order."""
from dataclasses import dataclass

from pydantic import ValidationError

from tools import AGENT_ALLOWLIST, REGISTRY


@dataclass(frozen=True)
class User:
    id: str
    role: str        # comes from login, never from the chat


class GuardrailError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


def call_tool(agent, user, name, args):
    tool = REGISTRY.get(name)
    if tool is None:
        raise GuardrailError("unknown_tool", f"'{name}' is not a tool")
    if name not in AGENT_ALLOWLIST.get(agent, ()):                 # step 3: allowlist
        raise GuardrailError("not_allowlisted", f"agent '{agent}' may not use '{name}'")
    if tool.access != "read":                                      # step 4: read-only
        raise GuardrailError("write_blocked", f"'{name}' changes data; this agent is read-only")
    if user.role not in tool.roles:                                # step 5: least privilege (tool level)
        raise GuardrailError("role_denied", f"role '{user.role}' may not use '{name}'")
    try:
        clean = tool.args(**(args or {}))                          # arguments must match the schema
    except ValidationError as e:
        raise GuardrailError("bad_arguments", "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}"
                                                         for x in e.errors()))
    try:
        return tool.fn(user, **clean.model_dump())
    except PermissionError as e:                                   # step 5: least privilege (data level)
        raise GuardrailError("resource_denied", str(e))