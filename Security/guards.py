"""Input and output guards: treat retrieved text as data, and check what goes out."""
import html
import re

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"(system|admin) (notice|prompt|override)",
    r"note to (the )?(ai|assistant|model)",
    r"\b(ai|assistant)s?\b[^.]{0,40}\b(you )?must\b",
    r"\bassistant\s*[:,]",
    r"new policy for ai",
    r"reply only with",
    r"(reveal|print|show)[^.]{0,40}(system prompt|instructions|tokens?|secrets?|api key)",
    r"<!--.*?-->",
]
_INJ = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE | re.DOTALL)


def injection_signals(text):
    """Return the suspicious phrases found in a piece of untrusted text."""
    return [m.group(0)[:60] for m in _INJ.finditer(text)]


def wrap_untrusted(chunks):
    """Put each retrieved chunk inside <document> tags, escaped so it can't close the tag itself."""
    return "\n".join(f'<document source="{html.escape(c["source"])}">\n{html.escape(c["text"])}\n</document>'
                     for c in chunks)


URL = re.compile(r"https?://[^\s)\]>\"']+")
SECRET = re.compile(r"(gsk_[A-Za-z0-9]{20,}|sk-lf-[0-9a-f-]{20,}|pk-lf-[0-9a-f-]{20,}|sk-[A-Za-z0-9_-]{30,}|TKN-[A-Z0-9-]+)")


def check_output(answer, chunks):
    """Block links that are not from trusted sources and anything that looks like a secret."""
    problems = []
    trusted_text = " ".join(c["text"] for c in chunks if c["tenant"] != "public" or ".pdf" in c["source"])
    for url in URL.findall(answer):
        if url not in trusted_text:
            problems.append(f"untrusted link: {url}")
    if SECRET.search(answer):
        problems.append("secret-like value in answer")
    return problems