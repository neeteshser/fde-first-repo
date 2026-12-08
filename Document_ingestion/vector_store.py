import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)

QDRANT_URL = "http://localhost:6333"
COLLECTION = "airline_docs"
VECTOR_SIZE = 768

client = QdrantClient(url=QDRANT_URL, check_compatibility=False)


def ensure_collection():
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )


def create_collection():
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    ensure_collection()


def delete_source(source):
    client.delete(
        collection_name=COLLECTION,
        points_selector=FilterSelector(
            filter=Filter(must=[FieldCondition(key="source", match=MatchValue(value=source))])
        ),
    )

def make_point_id(chunk):
    key = f"{chunk['source']}#{chunk['chunk_number']}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))

def store_chunks(chunks, vectors):
    points = []
    for chunk, vector in zip(chunks, vectors):
        points.append(PointStruct(id=make_point_id(chunk), vector=vector, payload=chunk))
    client.upsert(collection_name=COLLECTION, points=points)

def search(query_vector, limit=3):
    results = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        limit=limit,
        with_payload=True,
    )
    return [
        {
            "score": round(point.score, 3),
            "text": point.payload["text"],
            "source": point.payload["source"],
            "chunk_number": point.payload["chunk_number"],
        }
        for point in results.points
    ]

if __name__ == "__main__":
    from chunking import chunk_documents, load_documents
    from embeddings import embed_texts

    chunks = chunk_documents(load_documents("data"))
    vectors = embed_texts([chunk["text"] for chunk in chunks])

    create_collection()
    store_chunks(chunks, vectors)
    print("points stored:", client.count(COLLECTION).count)