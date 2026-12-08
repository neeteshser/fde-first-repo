import os
import time

from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

INDEX_NAME = "grocery-items"
DIMENSION = 384

grocery_items = [
    "fresh red apple from washington state",
    "ripe yellow banana from florida",
    "cherry from california with seeds",
    "date from nebraska with seeds",
    "elderberry from minnesota with seeds",
    "ripe purple fig from california with seeds",
    "grape from oregon with seeds",
    "almond butter, creamy texture, 16oz jar",
]

model = SentenceTransformer("all-MiniLM-L6-v2")

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

if not pc.has_index(INDEX_NAME):
    pc.create_index(
        name=INDEX_NAME,
        dimension=DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )

index = pc.Index(INDEX_NAME)

embeddings = model.encode(grocery_items).tolist()
index.upsert(
    vectors=[
        {"id": f"item-{i}", "values": embedding, "metadata": {"text": item}}
        for i, (item, embedding) in enumerate(zip(grocery_items, embeddings))
    ]
)

while index.describe_index_stats().total_vector_count < len(grocery_items):
    print("waiting for Pinecone to index the vectors...")
    time.sleep(2)

query = "i want apples from washington state"
results = index.query(
    vector=model.encode(query).tolist(),
    top_k=5,
    include_metadata=True,
)

for rank, match in enumerate(results.matches, start=1):
    print(f"Nearest neighbor {rank}: {match.metadata['text']} (cosine similarity: {match.score:.2f})")