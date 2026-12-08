from embeddings import embed_text
from vector_store import search


def retrieve(question, limit=3):
    query_vector = embed_text(question)
    return search(query_vector, limit)


if __name__ == "__main__":
    questions = [
        "How much is an extra bag at the airport?",
        "What happens if I cancel two days before my flight?",
        "What do I get with Silver status?",
        "Can I bring my dog on the plane?",
    ]
    for question in questions:
        print(f"\nQ: {question}")
        for result in retrieve(question):
            print(f"  {result['score']}  {result['source']}#{result['chunk_number']}  {result['text'][:70]}")