from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from chunking import load_docs, fixed_chunks, recursive_chunks

load_dotenv()

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

THRESHOLD = 0.3
REFUSAL = "I don't have information about this in the document."

USE_OLLAMA = True

if USE_OLLAMA:
    llm = ChatOllama(model="llama3.2", temperature=0)
else:
    llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=10)
    
parser = StrOutputParser()

answer_prompt = PromptTemplate.from_template(
    """Answer the question using only the context below.
If the answer is not in the context, reply with exactly: NO_ANSWER

Context:
{context}

Question: {question}
Answer:"""
)

rephrase_prompt = PromptTemplate.from_template(
    """Rewrite this question as a short search query using only the key terms.
Reply with the query only.

Question: {question}"""
)

answer_chain = answer_prompt | llm | parser
rephrase_chain = rephrase_prompt | llm | parser

def build_vectorstore(chunks, name):
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=name,
        collection_metadata={"hnsw:space": "cosine"},
    )

def retrieve(store, question, k=3, filter=None):
    results = store.similarity_search_with_relevance_scores(question, k=k, filter=filter)
    sources = []
    for doc, score in results:
        sources.append({
            "page": doc.metadata["page"] + 1,
            "score": round(score, 3),
            "strategy": doc.metadata["strategy"],
            "content": doc.page_content,
        })
    return sources

def retrieve_with_fallback(store, question, k=3):
    sources = retrieve(store, question, k=k)
    if sources and sources[0]["score"] >= THRESHOLD:
        return sources, False

    query = rephrase_chain.invoke({"question": question}).strip()
    return retrieve(store, query, k=k), True

def answer(store, question, k=3):
    sources, used_fallback = retrieve_with_fallback(store, question, k)
    sources = [s for s in sources if s["score"] >= THRESHOLD]

    # Guard 1: nothing relevant, so refuse without asking the LLM
    if not sources:
        return {"answer": REFUSAL, "refused": True, "reason": "low_score",
                "used_fallback": used_fallback, "sources": []}

    context = "\n\n".join(f"[page {s['page']}]\n{s['content']}" for s in sources)
    output = answer_chain.invoke({"context": context, "question": question})

    # Guard 2: the LLM says the context doesn't answer it
    if "NO_ANSWER" in output.upper():
        return {"answer": REFUSAL, "refused": True, "reason": "llm_no_answer",
                "used_fallback": used_fallback, "sources": []}

    return {
        "answer": output.strip(),
        "refused": False,
        "reason": None,
        "used_fallback": used_fallback,
        "sources": [
            {"page": s["page"], "score": s["score"],
             "snippet": " ".join(s["content"].split())[:150]}
            for s in sources
        ],
    }   
     
def print_response(question, result):
    print(f"\nQ: {question}")
    print(f"A: {result['answer']}")
    if result["used_fallback"]:
        print("   (fallback used: rephrased query)")
    if result["refused"]:
        print(f"   (refused: {result['reason']})")
    for s in result["sources"]:
        print(f"   - page {s['page']} (score {s['score']}): {s['snippet'][:80]}...")   
         
if __name__ == "__main__":
        docs = load_docs()
        store = build_vectorstore(recursive_chunks(docs), "v1-recursive")

        questions = [
            "What is vector search?",               # in the doc: should answer with sources
            "What is the capital of France?",       # off-topic: Guard 1 should refuse
            "When was vector search invented?",  # on-topic but not in the doc: Guard 2
        ]
        for q in questions:
            print_response(q, answer(store, q))