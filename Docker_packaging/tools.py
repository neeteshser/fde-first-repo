import re

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import reliability as rel
from config import settings
from reliability import call

# ---------- settings from the environment ----------
rel.TIMEOUTS["llm"] = settings.llm_timeout + 5          # outer limit a bit above the HTTP timeout
rel.llm_limiter.max_calls = settings.llm_rate_limit_per_min
rel.cache.ttl = settings.cache_ttl_seconds

# ---------- LLM ----------
llm = ChatGroq(model=settings.llm_model, api_key=settings.groq_api_key, temperature=0,
               max_retries=0, timeout=settings.llm_timeout)   # retries are in reliability.py
METHOD = "json_schema"

# ---------- knowledge base: PDF -> chunks -> Chroma ----------
PAGES = [
    Document(page_content=" ".join((p.extract_text() or "").split()), metadata={"page": i})
    for i, p in enumerate(PdfReader(settings.pdf_path).pages, start=1)
]
CHUNKS = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100).split_documents(PAGES)
store = Chroma.from_documents(
    CHUNKS,
    HuggingFaceEmbeddings(model_name=settings.embed_model),
    collection_name="orchestration",
    collection_metadata={"hnsw:space": "cosine"},
)
THRESHOLD = 0.3

# ---------- main tool: vector search ----------
def _vector_search(query, k):
    out = []
    for doc, score in store.similarity_search_with_relevance_scores(query, k=k):
        if score >= THRESHOLD:
            out.append({"page": doc.metadata["page"], "score": round(score, 3),
                        "text": doc.page_content, "source": "vector"})
    return out

# ---------- fallback tool: keyword search (no embeddings needed) ----------
STOP = {"the", "a", "an", "is", "of", "and", "or", "to", "in", "for", "what", "how",
        "does", "do", "with", "on", "are", "it", "be", "can"}

def _keyword_search(query, k):
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP]
    scored = []
    for c in CHUNKS:
        text = c.page_content.lower()
        hits = sum(1 for w in words if w in text)
        if hits:
            scored.append((hits, c))
    scored.sort(key=lambda x: -x[0])
    return [{"page": c.metadata["page"], "score": hits, "text": c.page_content, "source": "keyword"}
            for hits, c in scored[:k]]



# ---------- what agents call: cached, timed out, retried ----------
def vector_search(query, k=3):
    return call("vector_search", _vector_search, query, k, cache_key=("vector", query, k))


def keyword_search(query, k=3):
    return call("keyword_search", _keyword_search, query, k, cache_key=("keyword", query, k))
