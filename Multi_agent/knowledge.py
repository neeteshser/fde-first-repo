import re
from pathlib import Path
from pypdf import PdfReader

PDF = Path(__file__).resolve().parent / "search_guide.pdf"
STOP_WORDS = {"the", "a", "an", "is", "of", "and", "or", "to", "in", "for", "what", "how",
              "does", "do", "with", "on", "are", "it", "be", "can", "use", "using"}

PAGES = [{"page": i, "text": " ".join((p.extract_text() or "").split())}
         for i, p in enumerate(PdfReader(PDF).pages, start=1)]


def search(query: str, top_k: int = 2) -> str:
    """Return the top_k pages that best match the query, with page numbers."""
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP_WORDS]
    scored = []
    for p in PAGES:
        text = p["text"].lower()
        matched = sum(1 for w in words if w in text)
        if matched:
            scored.append(((matched, sum(text.count(w) for w in words)), p))

    if not scored:
        return f"No passages found for '{query}'."

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for _, p in scored[:top_k]:
        text = p["text"]
        pos = min(text.lower().find(w) for w in words if w in text.lower())
        start = max(0, pos - 150)
        results.append(f"[page {p['page']}] ...{text[start:start + 500]}...")
    return "\n\n".join(results)


if __name__ == "__main__":
    print(search("vector search databases"))