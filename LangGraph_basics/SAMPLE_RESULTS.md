# Sample execution results

## Simple question

**Question:** What is semantic search?

**Path:** intake → retrieve(1 queries, 3 docs) → draft(attempt 1) → validate(pass) → finalize

**Intake:** topics ['semantic search'], format `short paragraph`, constraints none

**Last validation:** passed=True (grounded=True, complete=True, format=True), issues: none

**Answer:**

Semantic search is a context‑based search approach that goes beyond matching exact words. Powered by AI and natural language processing, it converts text into numerical embeddings (using models such as BERT or OpenAI embeddings) and then matches queries based on meaning, recognizing synonyms, intent, and contextual cues (page 3). This allows search engines to retrieve relevant results even when the wording differs from the original query (page 1).

Sources: pages 1, 3

---

## Multi-topic, table

**Question:** Compare lexical, semantic and vector search in a table, and say which is easiest to set up.

**Path:** intake → retrieve(3 queries, 8 docs) → draft(attempt 1) → validate(pass) → finalize

**Intake:** topics ['lexical search', 'semantic search', 'vector search'], format `table`, constraints none

**Last validation:** passed=True (grounded=True, complete=True, format=True), issues: none

**Answer:**

**Comparison of Lexical, Semantic, and Vector Search**

| Feature | Lexical Search | Semantic Search | Vector Search |
|---------|----------------|-----------------|---------------|
| **Core Idea** | Matches exact words in the query to documents. | Uses AI/NLP to understand meaning and intent. | Converts content into high‑dimensional vectors and finds nearest‑neighbour vectors. | (page 1) |
| **Synonym / Context Handling** | No understanding of synonyms or context. | Recognizes synonyms, intent, and context‑aware search. | Handles synonyms implicitly through vector similarity. | (page 4) |
| **Typical Tools / Engines** | Standard keyword‑based engines (e.g., basic search boxes). | AI‑powered engines (Google, enterprise knowledge bases) using BERT, OpenAI embeddings, sentence transformers. | Vector databases such as Pinecone, FAISS, Milvus, ChromaDB. | (page 3), (page 8) |
| **Complexity / Expertise Needed** | Very low – straightforward keyword matching. | Medium – requires NLP models and embeddings. | High – requires vector indexing, similarity search, and specialized databases. | (page 8) |
| **Setup Difficulty** | Easiest to set up. | Requires AI/ML setup and model integration. | Requires advanced AI expertise and specialized vector database infrastructure. | (page 8) |
| **Typical Use‑Cases** | Basic document search, keyword‑driven queries. | AI‑powered search engines, enterprise knowledge bases. | Similarity search for text, images, or videos; recommendation systems. | (page 3), (page 8) |

**Easiest to Set Up**

Lexical search is the easiest to set up because it relies on simple keyword matching without the need for AI models or specialized databases. (page 1, page 4)

Sources: pages 1, 3, 4, 8

---

## Partly off-topic

**Question:** What is vector search, and how much does Pinecone cost per month?

**Path:** intake → retrieve(2 queries, 3 docs) → draft(attempt 1) → validate(pass) → finalize

**Intake:** topics ['vector search', 'Pinecone cost'], format `short paragraph`, constraints none

**Last validation:** passed=True (grounded=True, complete=True, format=True), issues: none

**Answer:**

Vector search is a similarity‑based search that converts text, images, or videos into high‑dimensional mathematical vectors and then finds the closest matching vectors in a vector database using metrics such as cosine similarity or Euclidean distance (page 3). The document does not provide information on Pinecone’s monthly cost.

Sources: pages 3, 8

---

## Off-topic

**Question:** Who won the 2022 FIFA World Cup?

**Path:** intake → retrieve(1 queries, 0 docs) → no_answer

**Intake:** topics ['2022 FIFA World Cup'], format `short paragraph`, constraints none

**Answer:**

I don't have information about this in the document.

---

## Retry demo (forced fail)

**Question:** What is vector search?

**Path:** intake → retrieve(1 queries, 3 docs) → draft(attempt 1) → validate(fail) → draft(attempt 2) → validate(pass) → finalize

**Intake:** topics ['vector search'], format `short paragraph`, constraints none

**Last validation:** passed=True (grounded=True, complete=True, format=True), issues: none

**Answer:**

Vector search is a similarity‑based search that converts text, images, or videos into high‑dimensional mathematical vectors and then finds the closest matching vectors using similarity metrics such as cosine similarity or Euclidean distance. The results are retrieved from vector databases like Pinecone, FAISS, Milvus, or ChromaDB, enabling the system to discover patterns and relationships beyond exact keyword matches (page 3, page 8).

Sources: pages 3, 8

---
