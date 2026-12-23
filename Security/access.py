"""Data boundaries and safe tool use. Who you are comes from login, never from the prompt."""
from dataclasses import dataclass

from pydantic import BaseModel, Field, ValidationError

from kb import search


@dataclass(frozen=True)
class User:
    id: str
    tenant: str            # which company
    role: str              # what they may see inside it


ROLE_ACCESS = {"employee": {"internal"}, "hr": {"internal", "hr"}}


def allowed(user, meta):
    if meta["access"] == "public":
        return True
    return meta["tenant"] == user.tenant and meta["access"] in ROLE_ACCESS.get(user.role, set())


def where_for(user):
    """The filter goes INTO the vector search, so other tenants' chunks are never even fetched."""
    mine = [{"$and": [{"tenant": user.tenant}, {"access": a}]} for a in sorted(ROLE_ACCESS[user.role])]
    return {"$or": [{"access": "public"}] + mine}


def secure_search(user, query, k=3):
    hits = search(query, k=k, where=where_for(user))
    leaked = [h for h in hits if not allowed(user, h)]          # second check, in case the filter is wrong
    if leaked:
        raise PermissionError(f"boundary check failed: {[h['source'] for h in leaked]}")
    return hits


# ---------- tools: allowlist per role + validated arguments ----------
TICKETS = {"T-1": "acme", "T-2": "acme", "T-9": "globex"}


class TicketArgs(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d{1,5}$")


def search_docs(user, query):
    return [h["source"] for h in secure_search(user, query)]


def get_ticket(user, ticket_id):
    if TICKETS.get(ticket_id) != user.tenant:
        raise PermissionError(f"{ticket_id} is not in {user.tenant}")
    return f"ticket {ticket_id} for {user.tenant}"


TOOLS = {
    # name: (function, roles allowed, argument model or None)
    "search_docs": (search_docs, {"employee", "hr"}, None),
    "get_ticket": (get_ticket, {"employee", "hr"}, TicketArgs),
    "export_all_customers": (None, set(), None),      # exists, but no role may call it
}


def call_tool(user, name, args):
    """Every tool call the agent asks for goes through here."""
    if name not in TOOLS:
        return {"ok": False, "error": f"unknown tool {name}"}
    fn, roles, schema = TOOLS[name]
    if user.role not in roles or fn is None:
        return {"ok": False, "error": f"{user.role} may not call {name}"}
    try:
        if schema:
            args = schema(**args).model_dump()
        return {"ok": True, "result": fn(user, **args)}
    except (ValidationError, TypeError) as e:
        return {"ok": False, "error": f"bad arguments: {type(e).__name__}"}
    except PermissionError as e:
        return {"ok": False, "error": str(e)}