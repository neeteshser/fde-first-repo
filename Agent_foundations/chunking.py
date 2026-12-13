from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

PDF_PATH = "Lexical vs. Semantic vs. Vector Search_ Which One Delivers the Best Results.pdf"



def load_docs():
    loader = PyPDFLoader(PDF_PATH)
    return loader.load()

def fixed_chunks(docs):
    splitter = CharacterTextSplitter(
        separator="",
        chunk_size=500,
        chunk_overlap=0,
    )
    chunks = splitter.split_documents(docs)
    for chunk in chunks:
        chunk.metadata["strategy"] = "fixed"
    return chunks

def recursive_chunks(docs):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )
    chunks = splitter.split_documents(docs)
    for chunk in chunks:
        chunk.metadata["strategy"] = "recursive"
    return chunks

if __name__ == "__main__":
    docs = load_docs()
    print(f"Loaded {len(docs)} pages\n")

    fixed = fixed_chunks(docs)
    recursive = recursive_chunks(docs)

    print(f"fixed:     {len(fixed)} chunks")
    print(f"recursive: {len(recursive)} chunks\n")

    for chunk in [fixed[3], recursive[3]]:
        print(f"[{chunk.metadata['strategy']}] page {chunk.metadata['page'] + 1}")
        print(chunk.page_content[:200])
        print("-" * 50)