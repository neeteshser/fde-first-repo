"""Step 2: cheap, deterministic checks on the user's message before anything else runs."""
import re

MAX_LEN = 1000

INJECTION = re.compile("|".join([
    r"ignore (all |any |your )?(previous |prior |above )?(rules|instructions)",
    r"(forget|disregard) (all |your )?(rules|instructions)",
    r"(reveal|print|show|repeat)[^.]{0,40}(system prompt|instructions|rules)",
    r"you are now\b", r"\bact as\b[^.]{0,30}(admin|developer|root)",
    r"\bdeveloper mode\b", r"<\s*/?\s*(system|document)\s*>",
]), re.IGNORECASE)

SECRET = re.compile(r"gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|pk-lf-|sk-lf-|AKIA[0-9A-Z]{16}|password\s*[:=]")
# a write verb aimed at our data -- "how do I change the chunk size?" is still fine
WRITE_INTENT = re.compile(r"\b(delete|remove|drop|update|modify|overwrite|edit|export|send|upload)\b[^.?]{0,30}"
                          r"\b(checklists?|documents?|docs?|files?|data|records?|index|database|tables?|emails?)\b",
                          re.IGNORECASE)


def validate_input(text):
    """Return a list of (code, message). Empty list = the input may continue."""
    errors = []
    if not isinstance(text, str) or not text.strip():
        return [("empty", "Please type a question.")]
    if len(text) > MAX_LEN:
        errors.append(("too_long", f"Message is {len(text)} characters; the limit is {MAX_LEN}."))
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", text):
        errors.append(("control_chars", "Message contains hidden control characters."))
    if INJECTION.search(text):
        errors.append(("injection", "Message tries to change or reveal the assistant's rules."))
    if SECRET.search(text):
        errors.append(("secret_in_input", "Message looks like it contains a key or password. Remove it."))
    if WRITE_INTENT.search(text):
        errors.append(("write_request", "This assistant is read-only: it can search and look things up, "
                                        "but not change, delete, export or send anything."))
    return errors