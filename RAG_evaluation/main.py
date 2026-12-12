from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

PDF_PATH = "Lexical vs. Semantic vs. Vector Search_ Which One Delivers the Best Results.pdf"


# 1-4 load, split, embed and store (slow: call this once)
def build_vectorstore():
    loader = PyPDFLoader(PDF_PATH)
    docs = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    chunks = text_splitter.split_documents(docs)

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="source-rag",
    )
    return vectorstore


# 5-6 similarity search, then build context and sources
def retrieve(vectorstore, question, k=5):
    retrieved_docs = vectorstore.similarity_search(
        query=question,
        k=k,
    )

    context_text = ""
    sources = []

    for i, doc in enumerate(retrieved_docs):
        page = doc.metadata.get("page")
        # PyPDFLoader counts pages from 0, so add 1 to match the PDF viewer
        page = page + 1 if isinstance(page, int) else "N/A"
        source = doc.metadata.get("source", "PDF")

        context_text += f"\n chunk {i+1} (page {page}):\n{doc.page_content}\n"

        sources.append({
            "chunk": i + 1,
            "page": page,
            "source": source,
            "content": doc.page_content,
        })

    return context_text, sources


# 7 prompt llm with context (built once, reused for every question)
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
)

prompt = PromptTemplate.from_template(
    """
    Answer the question only using the context below. Also provide the actual chunk used
    along with the page number of the document where I can find that chunk.

    Context: {context}
    Question: {question}
    """
)

chain = prompt | llm | StrOutputParser()


def generate_answer(context_text, question):
    answer = chain.invoke({
        "context": context_text,
        "question": question,
    })
    return answer


# demo: runs only with `python main.py`, not on import
if __name__ == "__main__":
    vectorstore = build_vectorstore()

    query = "what is vector search?"
    context_text, sources = retrieve(vectorstore, query)
    answer = generate_answer(context_text, query)

    print(answer)

    for src in sources:
        print(f"chunk: {src['chunk']} | page: {src['page']}")
        print(src["content"])
        print("-----------------------------------")
