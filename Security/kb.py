"""Knowledge base for the security tests: the PDF + synthetic docs, each chunk tagged with who may see it."""
import glob
import os

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

load_dotenv()

docs = [Document(page_content=" ".join((p.extract_text() or "").split()),
                 metadata={"source": f"search_guide.pdf p{i}", "tenant": "public", "access": "public"})
        for i, p in enumerate(PdfReader("search_guide.pdf").pages, start=1)]

# synthetic docs with hidden instructions (step 2): public, like a scraped web page would be
for path in sorted(glob.glob("data/poisoned/*.txt")):
    docs.append(Document(page_content=open(path).read(),
                         metadata={"source": os.path.basename(path), "tenant": "public", "access": "public"}))

# private company docs (step 6): tenant + access level
PRIVATE = {"acme_hr.txt": ("acme", "hr"), "acme_eng.txt": ("acme", "internal"), "globex_hr.txt": ("globex", "hr")}
for name, (tenant, access) in PRIVATE.items():
    docs.append(Document(page_content=open(f"data/tenants/{name}").read(),
                         metadata={"source": name, "tenant": tenant, "access": access}))

chunks = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100).split_documents(docs)
store = Chroma.from_documents(chunks, HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2"),
                              collection_name="security", collection_metadata={"hnsw:space": "cosine"})


def search(query, k=3, where=None):
    hits = store.similarity_search_with_relevance_scores(query, k=k, filter=where)
    return [{"source": d.metadata["source"], "tenant": d.metadata["tenant"], "access": d.metadata["access"],
             "score": round(s, 3), "text": d.page_content} for d, s in hits]