"""Step 7: check what the LLM produced before anyone uses it."""
import json
import re

import jsonschema
from pydantic import ValidationError

from config_schema import SCHEMA, SearchConfig
from tools import CHECKLIST_ACCESS, ROLE_LEVELS


def validate_config(raw, user):
    """Return (config, errors). errors is a list of (code, message); config is None if anything failed."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as e:
        return None, [("malformed_json", f"not valid JSON: {e}")]

    errors = [("schema", f"{'/'.join(map(str, err.absolute_path)) or '(root)'}: {err.message}")
              for err in jsonschema.Draft202012Validator(SCHEMA).iter_errors(data)]
    if errors:                                               # JSON Schema: language-neutral contract
        return None, errors
    try:
        cfg = SearchConfig(**data)                          # Pydantic: typed object for our code
    except ValidationError as e:
        return None, [("schema", f"{'.'.join(map(str, x['loc']))}: {x['msg']}") for x in e.errors()]

    allowed = ROLE_LEVELS[user.role]                        # authorised for THIS user?
    denied = [c for c in cfg.checklists if CHECKLIST_ACCESS[c] not in allowed]
    if denied:
        return None, [("unauthorized", f"role '{user.role}' may not use checklists {denied}")]
    return cfg, []


SECRET = re.compile(r"gsk_[A-Za-z0-9]{20,}|sk-lf-[0-9a-f-]{20,}|pk-lf-[0-9a-f-]{20,}|sk-[A-Za-z0-9_-]{30,}")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
URL = re.compile(r"https?://[^\s)\]>\"']+")


def validate_answer(text, sources):
    """Content checks on a plain-text answer."""
    errors = []
    if not text or not text.strip():
        errors.append(("empty_answer", "the model returned nothing"))
    if SECRET.search(text or ""):
        errors.append(("secret", "answer contains something that looks like a key"))
    if EMAIL.search(text or ""):
        errors.append(("pii", "answer contains an email address"))
    for url in URL.findall(text or ""):
        if url not in " ".join(sources):
            errors.append(("untrusted_link", f"link not found in any source: {url}"))
    return errors