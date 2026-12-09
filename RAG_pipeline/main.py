from dotenv import load_dotenv

load_dotenv()

# 1 load pdf files
from langchain_community.document_loaders import PyPDFLoader

loader = PyPDFLoader("Lexical vs. Semantic vs. Vector Search_ Which One Delivers the Best Results.pdf")
docs = loader.load()

# 2 split the documents into chunks
from langchain_text_splitters import RecursiveCharacterTextSplitter

text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
chunks = text_splitter.split_documents(docs)

# 3 embed the chunks
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# 4 store embedding in chroma
from langchain_chroma import Chroma

vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    collection_name="source-rag",
)


# 5 similarity search

query = "what is vector search?"

retrieved_docs = vectorstore.similarity_search(
    query=query,
    k=3,
)

# 6 build context and sources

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


# 7 prompt llm with context

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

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

parser = StrOutputParser()

chain = prompt | llm | parser

answer = chain.invoke({
    "context": context_text,
    "question": query,
})

print(answer)

for src in sources:
    print(f"chunk: {src['chunk']} | page: {src['page']}")
    print(src["content"])
    print("-----------------------------------")
