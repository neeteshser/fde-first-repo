from pathlib import Path

from docx import Document
from pypdf import PdfReader

SUPPORTED_TYPES = {".txt", ".md", ".pdf", ".docx"}


def clean_text(text):
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def extract_text(path):
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix in (".txt", ".md"):
        text = path.read_text(encoding="utf-8")

    elif suffix == ".pdf":
        reader = PdfReader(path)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)

    elif suffix == ".docx":
        document = Document(path)
        text = "\n\n".join(p.text for p in document.paragraphs if p.text.strip())

    else:
        raise ValueError(f"Unsupported file type '{suffix}'. Supported: {sorted(SUPPORTED_TYPES)}")

    text = clean_text(text)
    if not text:
        raise ValueError(f"No text found in '{path.name}'. If it is a scanned PDF, it needs OCR.")
    return text


if __name__ == "__main__":
    import sys

    text = extract_text(sys.argv[1])
    print(f"{len(text)} characters extracted\n")
    print(text)