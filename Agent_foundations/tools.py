from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

from chunking import load_docs, recursive_chunks

load_dotenv()


THRESHOLD = 0.3
USE_OLLAMA = False

if USE_OLLAMA:
    llm = ChatOllama(model="llama3.2", temperature=0)
else:
    llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=10)

# ---------- vector store (built once) ----------
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
store = Chroma.from_documents(
    documents=recursive_chunks(load_docs()),
    embedding=embeddings,
    collection_name="agent-docs",
    collection_metadata={"hnsw:space": "cosine"},
)


# tool 1: document search 
@tool
def search_documents(query: str) -> str:
    """Search the knowledge base PDF about lexical, semantic and vector search.
    Use it for any question about search types, embeddings, vector databases,
    or how they compare. Input: a short search query.
    Returns matching passages with page numbers."""
    results = store.similarity_search_with_relevance_scores(query, k=3)
    results = [(doc, score) for doc, score in results if score >= THRESHOLD]

    if not results:
        return "No relevant information found."

    parts = []
    for doc, score in results:
        page = doc.metadata["page"] + 1
        text = " ".join(doc.page_content.split())
        parts.append(f"[page {page}, score {score:.2f}]\n{text}")
    return "\n\n".join(parts)


# tool 2: requirement parsing 
class Requirements(BaseModel):
    goal: str = Field(description="what the user wants, in one sentence")
    topics: List[str] = Field(description="separate topics to look up, one per item")
    constraints: List[str] = Field(description="limits like length, audience or focus")
    output_format: str = Field(description="how the answer should look, e.g. bullets, table, short paragraph")


parser_llm = llm.with_structured_output(Requirements, method="json_schema")

PARSE_PROMPT = """Read the user's request below and fill in the fields.
- goal: what the user wants, in their words, one sentence
- topics: each separate thing to look up
- constraints: limits they mention (length, audience, level)
- output_format: the format they asked for; if they didn't say, use "short paragraph"

User request:
{req}"""

@tool
def parse_requirements(user_request: str) -> str:
    """Break a user request into a clear goal, a list of topics to search,
    constraints and the wanted answer format. Use it first when the request
    is long, has several parts, or is unclear. Input: the user's full request."""
    req = parser_llm.invoke(PARSE_PROMPT.format(req=user_request))
    return req.model_dump_json(indent=2)


# test
if __name__ == "__main__":
    print(search_documents.invoke({"query": "what is vector search"})[:300])
    print()
    print(search_documents.invoke({"query": "capital of France"}))
    print()
    print(parse_requirements.invoke({
        "user_request": "I'm new to this. Explain the difference between lexical "
                        "and vector search, and tell me which one is faster. "
                        "Keep it short, bullet points please."
    }))