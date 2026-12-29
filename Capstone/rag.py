"""RAG pipeline: CXone notes (markdown) -> one chunk per section -> Chroma + keyword index -> hybrid search."""
import re
import threading
from pathlib import Path

from langchain_core.documents import Document

import reliability as rel
from config import settings

STOP = {"the", "a", "an", "is", "of", "and", "or", "to", "in", "for", "what", "how", "does", "do",
        "with", "on", "are", "it", "be", "can", "we", "our", "they", "want", "need", "when", "should"}
MIN_SCORE = 0.25          # below this a chunk is not relevant enough to show


# ---------- ingestion: every "## " section is one chunk with a stable id ----------
def load_chunks(folder=settings.knowledge_dir):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text()
        title = re.search(r"^# (.+)$", text, re.M).group(1).strip()
        for n, part in enumerate(re.split(r"^## ", text, flags=re.M)[1:], start=1):
            section, _, body = part.partition("\n")
            chunks.append(Document(
                page_content=" ".join(body.split()),
                metadata={"id": f"{path.stem}#{n}", "doc": title, "section": section.strip()}))
    return chunks


CHUNKS = load_chunks()
BY_ID = {c.metadata["id"]: c for c in CHUNKS}
_store = None
_store_lock = threading.Lock()


def store():
    """Vector index, built once on first use. Only the MCP server builds it (torch + model = ~1 GB of memory);
    the app's local fallback is keyword-only, so the app never loads the model."""
    global _store
    with _store_lock:                      # two threads must never build it at the same time
        if _store is not None:
            return _store
        from langchain_chroma import Chroma
        from langchain_huggingface import HuggingFaceEmbeddings
        _store = Chroma.from_documents(
            CHUNKS, HuggingFaceEmbeddings(model_name=settings.embed_model),
            collection_name="cxone_knowledge", collection_metadata={"hnsw:space": "cosine"})
        return _store


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


# ---------- the two searches ----------
def _vector(query, k):
    return {d.metadata["id"]: s for d, s in store().similarity_search_with_relevance_scores(query, k=k)}


def _keyword(query, k):
    q = set(words(query))
    if not q:
        return {}
    scores = {}
    for c in CHUNKS:
        text = set(words(c.page_content + " " + c.metadata["section"]))
        hit = len(q & text) / len(q)                   # share of query words found in the chunk
        if hit:
            scores[c.metadata["id"]] = hit
    return dict(sorted(scores.items(), key=lambda x: -x[1])[:k])


def _result(cid, score, mode):
    c = BY_ID[cid]
    return {"id": cid, "doc": c.metadata["doc"], "section": c.metadata["section"],
            "score": round(score, 3), "mode": mode, "text": c.page_content}


# ---------- hybrid search: vector + keyword; keyword only if asked, or if vector search fails ----------
def search(query, k=4, vector=True):
    kw = rel.call("keyword_search", _keyword, query, k * 2, cache_key=("kw", query, k))
    if not vector:
        return [_result(cid, s, "keyword") for cid, s in list(kw.items())[:k]]
    try:
        store()                            # loading the model is slow: do it before the 5 s search timeout starts
        vec = rel.call("vector_search", _vector, query, k * 2, cache_key=("vec", query, k))
    except Exception as e:
        rel.event("vector_failed_using_keyword", kind=rel.classify(e).kind)
        return [_result(cid, s, "keyword") for cid, s in list(kw.items())[:k]]

    combined = {cid: 0.7 * vec.get(cid, 0) + 0.3 * kw.get(cid, 0) for cid in set(vec) | set(kw)}
    best = sorted(combined.items(), key=lambda x: -x[1])[:k]
    return [_result(cid, s, "hybrid") for cid, s in best if s >= MIN_SCORE]

