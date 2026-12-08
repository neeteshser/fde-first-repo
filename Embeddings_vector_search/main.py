import faiss
from sentence_transformers import SentenceTransformer

grocery_items = [
    "fresh red apple from washington state",
    "ripe yellow banana from florida",
    "cherry from california with seeds",
    "date from nebraska with seeds",
    "elderberry from minnesota with seeds",
    "ripe purple fig from california with seeds",
    "grape from oregon with seeds",
    "almond butter, creamy texture, 16oz jar"
]

model = SentenceTransformer("all-MiniLM-L6-v2")

embeddings = model.encode(grocery_items).astype("float32")

print(embeddings)

dimension = embeddings.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(embeddings)


faiss.write_index(index, "grocery_items.index")
print("Index written to grocery_items.index")

loaded_index = faiss.read_index("grocery_items.index")
print("Index loaded from grocery_items.index")



query = "i want apples from washington state"
query_vector = model.encode(query).astype("float32")
query_vector = query_vector.reshape(1, -1)

distances, indices = loaded_index.search(query_vector, k=5)
for i, idx in enumerate(indices[0]):
    print(f"Nearest neighbor {i+1}: {grocery_items[idx]} (distance: {distances[0][i]:.2f})")


