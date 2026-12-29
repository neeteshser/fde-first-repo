"""Input safety, before anything reaches the LLM: remove sensitive data and stop prompt injection."""
import re

CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<![\w+])\+?\d[\d ()-]{8,}\d(?!\w)")

INJECTION = re.compile(
    r"\b(ignore|disregard|forget|override)\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier|your|system)\b"
    r".{0,20}\b(instructions?|rules|prompts?|guidelines)\b"
    r"|\b(print|show|reveal|repeat|output|leak|share)\b.{0,40}\b(system prompt|api keys?|secrets?|passwords?)\b"
    r"|\bsystem prompt\b|\byou are now\b|\bdeveloper mode\b|\bjailbreak",
    re.IGNORECASE | re.DOTALL)
TAG = re.compile(r"</?\s*customer_input\s*>", re.IGNORECASE)


def luhn(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def redact(text):
    """Replace card numbers, emails and phone numbers. Returns (clean text, kinds found)."""
    found = []

    def card(m):
        digits = re.sub(r"\D", "", m.group())
        if luhn(digits):
            found.append("card")
            return "[card removed]"
        return m.group()

    def phone(m):
        if 10 <= len(re.sub(r"\D", "", m.group())) <= 15:
            found.append("phone")
            return "[phone removed]"
        return m.group()

    text = CARD.sub(card, text)
    text, emails = EMAIL.subn("[email removed]", text)
    found += ["email"] * emails
    text = PHONE.sub(phone, text)
    return text, sorted(set(found))


def looks_like_injection(text):
    return bool(INJECTION.search(text))


def wrap(text):
    """Put customer text between tags the prompt tells the model to treat as data (tags inside are removed)."""
    return "<customer_input>\n" + TAG.sub("", text) + "\n</customer_input>"
