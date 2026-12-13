import requests

API_URL = "http://127.0.0.1:8000/ask"

SAMPLES = [
    ("Simple question", "What is semantic search?"),
    ("Multi-part request", "I'm new to this. Compare lexical, semantic and vector search, "
                           "say which is easiest to set up, and use a table."),
    ("Partly off-topic", "What is vector search, and how much does Pinecone cost per month?"),
    ("Off-topic", "Who won the 2022 FIFA World Cup?"),
    ("Greeting", "hi"),
]

for label, question in SAMPLES:
    print(f"\n=== {label} ===")
    resp = requests.post(API_URL, json={"question": question}, timeout=300)
    resp.raise_for_status()
    data = resp.json()
    print(f"steps: {data['steps']} | searches: {data['searches']}")

print("\nDone. Answers saved by the API to SAMPLE_OUTPUTS.md")