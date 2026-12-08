import time
from pathlib import Path

from chunking import chunk_documents, load_documents
from embeddings import embed_texts
from extractors import extract_text
from vector_store import create_collection, delete_source, ensure_collection, store_chunks

DATA_FOLDER = "data"


def ingest(folder=DATA_FOLDER):
    start = time.time()

    documents = load_documents(folder)
    chunks = chunk_documents(documents)
    if not chunks:
        raise ValueError(f"No text found in supported files in '{folder}'")

    vectors = embed_texts([chunk["text"] for chunk in chunks])

    create_collection()
    store_chunks(chunks, vectors)

    return {
        "documents": len(documents),
        "chunks": len(chunks),
        "seconds": round(time.time() - start, 2),
    }


def ingest_file(path):
    start = time.time()
    path = Path(path)

    documents = [{"source": path.name, "text": extract_text(path)}]
    chunks = chunk_documents(documents)
    vectors = embed_texts([chunk["text"] for chunk in chunks])

    ensure_collection()
    delete_source(path.name)
    store_chunks(chunks, vectors)

    return {
        "file": path.name,
        "chunks": len(chunks),
        "seconds": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    print(ingest())