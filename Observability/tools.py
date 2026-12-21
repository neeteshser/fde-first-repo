import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_chroma import Chroma
from langfuse import observe
load_dotenv()

# ---------- LLM (switch when Groq quota is back) ----------
USE_OLLAMA = False
if USE_OLLAMA:
    from langchain_ollama import ChatOllama
    MODEL = "llama3.2"
    llm = ChatOllama(model=MODEL, temperature=0)
    METHOD = "function_calling"
else:
    from langchain_groq import ChatGroq
    MODEL = "openai/gpt-oss-20b"
    llm = ChatGroq(model=MODEL, temperature=0, max_retries=2, timeout=30)
    METHOD = "json_schema"

# ---------- knowledge base: PDF -> chunks -> Chroma ----------
PDF = "search_guide.pdf"
PAGES = [
    Document(page_content=" ".join((p.extract_text() or "").split()), metadata={"page": i})
    for i, p in enumerate(PdfReader(PDF).pages, start=1)
]
CHUNKS = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100).split_documents(PAGES)
store = Chroma.from_documents(
    CHUNKS,
    HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2"),
    collection_name="orchestration",
    collection_metadata={"hnsw:space": "cosine"},
)
THRESHOLD = 0.3

# ---------- timeout helper ----------
_pool = ThreadPoolExecutor(max_workers=4)

def with_timeout(fn, seconds, *args, **kwargs):
    future = _pool.submit(fn, *args, **kwargs)
    try:
        return future.result(timeout=seconds)
    except FutureTimeout:
        raise TimeoutError(f"{getattr(fn, '__name__', 'call')} took longer than {seconds}s")

@observe(name="vector_search", as_type="retriever")   
# ---------- main tool: vector search ----------
def vector_search(query, k=3):
    out = []
    for doc, score in store.similarity_search_with_relevance_scores(query, k=k):
        if score >= THRESHOLD:
            out.append({"page": doc.metadata["page"], "score": round(score, 3),
                        "text": doc.page_content, "source": "vector"})
    return out

# ---------- fallback tool: keyword search (no embeddings needed) ----------
STOP = {"the", "a", "an", "is", "of", "and", "or", "to", "in", "for", "what", "how",
        "does", "do", "with", "on", "are", "it", "be", "can"}

@observe(name="keyword_search", as_type="retriever")
def keyword_search(query, k=3):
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
    