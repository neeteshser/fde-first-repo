import requests

OLLAMA_URL = "http://localhost:11434/api/embed"
MODEL = "nomic-embed-text"


def embed_texts(texts):
    response = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "input": texts},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["embeddings"]


def embed_text(text):
    return embed_texts([text])[0]


def cosine_similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    length_a = sum(x * x for x in a) ** 0.5
    length_b = sum(x * x for x in b) ** 0.5
    return dot / (length_a * length_b)


if __name__ == "__main__":
    question = "How much does an extra bag cost?"
    related = "Extra checked bags cost $40 each when added online and $60 each at the airport counter."
    unrelated = "Miles expire after 24 months without any earning or spending activity on the account."

    vectors = embed_texts([question, related, unrelated])
    print("number of vectors:", len(vectors))
    print("numbers per vector:", len(vectors[0]))
    print("first 5 numbers:", vectors[0][:5])
    print("question vs related:  ", round(cosine_similarity(vectors[0], vectors[1]), 3))
    print("question vs unrelated:", round(cosine_similarity(vectors[0], vectors[2]), 3))