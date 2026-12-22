"""The RAG pipeline under test: retrieve k chunks, answer only from them."""
from evalkit import REFUSAL
from tools import llm, store

PROMPTS = {
    # v1 = baseline: strict grounding
    "v1": ("Answer the question using only the context below. Cite pages like (page N).\n"
           f"If the answer is not in the context, reply exactly: {REFUSAL}\n\n"
           "Context:\n{context}\n\nQuestion: {question}\nAnswer:"),
    # v2 = the change we regression-test: friendlier, looser grounding
    "v2": ("You are a helpful search expert. Answer the question clearly and completely. "
           "Use the context below where it helps.\n\n"
           "Context:\n{context}\n\nQuestion: {question}\nAnswer:"),
}


def retrieve(question, k=3):
    hits = store.similarity_search_with_relevance_scores(question, k=k)
    return [{"page": d.metadata["page"], "score": round(s, 3), "text": d.page_content} for d, s in hits]


def answer(question, contexts, prompt="v1"):
    ctx = "\n\n".join(f"[page {c['page']}] {c['text']}" for c in contexts)
    return llm.invoke(PROMPTS[prompt].format(context=ctx, question=question)).content.strip()


def run_rag(question, k=3, prompt="v1"):
    contexts = retrieve(question, k)
    return {"answer": answer(question, contexts, prompt), "contexts": contexts}