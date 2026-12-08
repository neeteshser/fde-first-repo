import requests

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
CHAT_MODEL = "llama3.2"

SYSTEM_PROMPT = (
    "You answer questions about Skyline Airways using only the numbered context passages. "
    "If the passages do not contain the answer, reply exactly: I don't know based on the documents. "
    "After each fact, cite the passage number in square brackets, like [1]. "
    "Keep the answer to 3 sentences or fewer."
)


def build_context(chunks):
    return "\n\n".join(
        f"[{number}] (from {chunk['source']}) {chunk['text']}"
        for number, chunk in enumerate(chunks, start=1)
    )


def generate_answer(question, chunks):
    response = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": CHAT_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{build_context(chunks)}\n\nQuestion: {question}"},
            ],
            "stream": False,
            "options": {"temperature": 0},
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["message"]["content"].strip()