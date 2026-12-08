import chromadb
from sentence_transformers import SentenceTransformer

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

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection(
    name="grocery_items",
    metadata={"hnsw:space": "cosine"},
)

embeddings = model.encode(grocery_items).tolist()
collection.upsert(
    ids=[f"item-{i}" for i in range(len(grocery_items))],
    embeddings=embeddings,
    documents=grocery_items,
)
print("items stored:", collection.count())

query = "i want apples from washington state"
results = collection.query(
    query_embeddings=[model.encode(query).tolist()],
    n_results=5,
)

for rank, (document, distance) in enumerate(zip(results["documents"][0], results["distances"][0]), start=1):
    print(f"Nearest neighbor {rank}: {document} (cosine distance: {distance:.2f})")