# from pathlib import Path


# def load_documents(folder):
#     documents = []
#     for path in sorted(Path(folder).glob("*.txt")):
#         text = path.read_text(encoding="utf-8")
#         documents.append({"source": path.name, "text": text})
#     return documents


# def chunk_text(text):
#     paragraphs = text.split("\n\n")
#     return [p.strip() for p in paragraphs if p.strip()]


# def chunk_documents(documents):
#     chunks = []
#     for doc in documents:
#         for number, paragraph in enumerate(chunk_text(doc["text"])):
#             chunks.append({
#                 "text": paragraph,
#                 "source": doc["source"],
#                 "chunk_number": number,
#             })
#     return chunks


# if __name__ == "__main__":
#     docs = load_documents("data")
#     chunks = chunk_documents(docs)
#     print(f"Loaded {len(docs)} documents, made {len(chunks)} chunks")
#     for chunk in chunks:
#         print(chunk["source"], chunk["chunk_number"], "-", chunk["text"][:60])

import re
from pathlib import Path

from extractors import SUPPORTED_TYPES, extract_text

MAX_CHARS = 300
OVERLAP_SENTENCES = 1


def load_documents(folder):
    documents = []
    for path in sorted(Path(folder).iterdir()):
        if path.suffix.lower() in SUPPORTED_TYPES:
            documents.append({"source": path.name, "text": extract_text(path)})
    return documents


def split_sentences(text):
    text = " ".join(text.split())
    return re.split(r"(?<=[.!?])\s+", text)


def chunk_by_size(text, max_chars=MAX_CHARS, overlap_sentences=OVERLAP_SENTENCES):
    chunks = []
    current = []
    for sentence in split_sentences(text):
        too_long = len(" ".join(current + [sentence])) > max_chars
        if too_long and len(current) > overlap_sentences:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_documents(documents):
    chunks = []
    for doc in documents:
        for number, text in enumerate(chunk_by_size(doc["text"])):
            chunks.append({
                "text": text,
                "source": doc["source"],
                "chunk_number": number,
            })
    return chunks


if __name__ == "__main__":
    import sys

    folder = sys.argv[1] if len(sys.argv) > 1 else "data"
    docs = load_documents(folder)
    chunks = chunk_documents(docs)
    print(f"Loaded {len(docs)} documents, made {len(chunks)} chunks\n")
    for chunk in chunks:
        print(f"{chunk['source']}#{chunk['chunk_number']} ({len(chunk['text'])} chars)")
        print(f"   {chunk['text']}\n")