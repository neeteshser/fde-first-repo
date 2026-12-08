from generation import generate_answer
from retrieval import retrieve


def ask(question, limit=3):
    chunks = retrieve(question, limit)
    answer = generate_answer(question, chunks)
    return {"question": question, "answer": answer, "sources": chunks}


if __name__ == "__main__":
    import sys

    result = ask(sys.argv[1])
    print("Answer:", result["answer"])
    print("\nSources:")
    for number, source in enumerate(result["sources"], start=1):
        print(f"  [{number}] {source['source']} (score {source['score']})")