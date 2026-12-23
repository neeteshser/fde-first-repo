"""Find and mask personal data before it reaches an LLM. Regex-based: fast and local, but not perfect."""
import re


def luhn_ok(number):
    digits = [int(d) for d in re.sub(r"\D", "", number)][::-1]
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(digits))
    return len(digits) >= 13 and total % 10 == 0


PATTERNS = {                       # order matters: specific before general
    "EMAIL": r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "CARD": r"\b\d{4}([ -]?)\d{4}\1\d{4}\1\d{4}\b"                    # 16 digits, same separator
            r"|\b\d{4}([ -]?)\d{6}\2\d{5}\b",                          # Amex 4-6-5
    "PHONE": r"(?<!\w)\+\d{1,3}[ -]?\d{5}[ -]?\d{5}\b"                  # +91 98765 43210
             r"|(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}\b",  # +1 415-555-0132
    "IP": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "NAME": r"(?:my name is|name:|Hi,?)\s+([A-Z][a-z]+ [A-Z][a-z]+)"    # names only by context
            r"|\b([A-Z][a-z]+ [A-Z][a-z]+)(?= here| wants)",
}
CHECKS = {"CARD": luhn_ok}          # a 16-digit number is only a card if the checksum passes


def NAME_GROUP(m):
    return 1 if m.group(1) else 2       # which of the two name patterns matched


def detect(text):
    found, taken = [], []
    for kind, pattern in PATTERNS.items():
        for m in re.finditer(pattern, text, flags=re.MULTILINE):
            group = NAME_GROUP(m) if kind == "NAME" else 0
            start, end = m.span(group)
            value = text[start:end]
            if kind in CHECKS and not CHECKS[kind](value):
                taken.append((start, end))      # a long number that isn't a card: not PII, don't re-match it
                continue
            if any(s < end and start < e for s, e in taken):   # already covered by an earlier type
                continue
            taken.append((start, end))
            found.append({"type": kind, "value": value, "start": start, "end": end})
    return sorted(found, key=lambda f: f["start"])


def redact(text):
    """Replace PII with placeholders like <EMAIL_1>. The mapping stays on our side to restore later."""
    mapping, counters, out, last = {}, {}, [], 0
    for f in detect(text):
        if f["value"] not in mapping:
            counters[f["type"]] = counters.get(f["type"], 0) + 1
            mapping[f["value"]] = f"<{f['type']}_{counters[f['type']]}>"
        out += [text[last:f["start"]], mapping[f["value"]]]
        last = f["end"]
    out.append(text[last:])
    return "".join(out), {v: k for k, v in mapping.items()}


def restore(text, mapping):
    for placeholder, value in mapping.items():
        text = text.replace(placeholder, value)
    return text


SENSITIVE_COLUMNS = {"name", "email", "phone", "ssn", "card_number", "address", "dob"}


def scan_csv(rows):
    """For tables: flag columns by name, and also by content (catches PII hiding in free-text columns)."""
    report = {}
    for col in rows[0]:
        kinds = {f["type"] for r in rows for f in detect(r[col] or "")}
        if col.lower() in SENSITIVE_COLUMNS or kinds:
            report[col] = sorted(kinds) or ["by column name"]
    return report