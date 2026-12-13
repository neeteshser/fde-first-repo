# Sample queries and responses

## What is semantic search?

*2026-12-13 18:14*

**Searches:** ['semantic search']  
**Pages retrieved:** [1, 3]  
**Steps:** 2

**Answer:**

Semantic search is a search paradigm that goes beyond matching exact words. It uses artificial intelligence and natural language processing (NLP) to understand the meaning behind a query. By converting text into numerical embeddings—often with models such as BERT or other sentence transformers—semantic search can recognize synonyms, intent, and contextual relationships, returning results that are relevant even if they don’t contain the exact query terms.  

Sources: pages 1, 3

---

## I'm new to this. Compare lexical, semantic and vector search, say which is easiest to set up, and use a table.

*2026-12-13 18:14*

**Searches:** ['lexical search', 'semantic search', 'vector search']  
**Pages retrieved:** [1, 3, 4, 8]  
**Steps:** 5

**Parsed requirements:** `{'goal': 'Compare lexical, semantic and vector search, say which is easiest to set up, and use a table.', 'topics': ['lexical search', 'semantic search', 'vector search'], 'constraints': ['beginner level'], 'output_format': 'table'}`

**Answer:**

**Comparison of Lexical, Semantic, and Vector Search**

| Feature | Lexical Search | Semantic Search | Vector Search |
|---------|----------------|-----------------|---------------|
| **What it does** | Matches exact words in a query to words in documents. | Uses NLP/LLMs (e.g., BERT, sentence transformers) to understand meaning, synonyms, and context. | Converts text (or other media) into high‑dimensional vectors and retrieves the most similar vectors using similarity metrics (cosine, Euclidean). |
| **Key Strengths** | • Very fast and simple to implement.<br>• Works well for exact keyword queries. | • Handles synonyms and intent.<br>• Provides context‑aware results. | • Finds semantically related content even when wording differs.<br>• Works across modalities (text, image, video). |
| **Key Weaknesses** | • No understanding of synonyms or context.<br>• Misses relevant results that use different wording. | • Requires NLP models and embeddings.<br>• More computationally intensive. | • Needs a vector database (FAISS, Pinecone, Milvus, ChromaDB).<br>• Requires embedding generation and indexing. |
| **Typical Setup Complexity** | **Easiest** – just index text and run keyword queries. | Moderate – need to generate embeddings and run similarity search. | Most complex – need embeddings, a vector store, and similarity search logic. |
| **When to Use** | Simple keyword‑based search engines, small datasets. | Enterprise knowledge bases, AI‑powered search where meaning matters. | Large‑scale semantic search, multimodal retrieval, or when exact wording is unreliable. |

**Easiest to set up:** Lexical search, because it only requires indexing plain text and performing keyword matching, with no need for embeddings or specialized databases.

**Sources:** Pages 1, 4, 3, and 8.

---

## What is vector search, and how much does Pinecone cost per month?

*2026-12-13 18:14*

**Searches:** ['vector search', 'Pinecone pricing']  
**Pages retrieved:** [3, 8]  
**Steps:** 4

**Parsed requirements:** `{'goal': 'What is vector search, and how much does Pinecone cost per month?', 'topics': ['vector search', 'Pinecone pricing'], 'constraints': [], 'output_format': 'short paragraph'}`

**Answer:**

Vector search, also known as similarity‑based search, transforms text, images, or other data into high‑dimensional mathematical vectors and then finds the most similar vectors in a vector database. It uses similarity metrics such as cosine similarity or Euclidean distance to retrieve items that share patterns or relationships beyond exact keyword matches. Common vector databases include Pinecone, FAISS, Milvus, and ChromaDB, and the technique is often combined with lexical search for hybrid results.  

Pinecone’s monthly cost is not mentioned in the document.  

Sources: pages 3, 8

---

## Who won the 2022 FIFA World Cup?

*2026-12-13 18:14*

**Searches:** ['2022 FIFA World Cup winner']  
**Pages retrieved:** none  
**Steps:** 2

**Answer:**

That part is not in the document.  

Sources:

---

## hi

*2026-12-13 18:14*

**Searches:** none  
**Pages retrieved:** none  
**Steps:** 1

**Answer:**

Hello! How can I help you today?

---

## what is AI search

*2026-12-13 18:14*

**Searches:** ['AI search']  
**Pages retrieved:** [3, 10, 11]  
**Steps:** 2

**Answer:**

AI search refers to search systems that use machine‑learning techniques to understand user intent and deliver more relevant results. It goes beyond simple keyword matching by employing context‑aware algorithms, predictive models, and real‑time embeddings to anticipate what users are looking for and provide personalized, proactive results.  

Sources: pages 3, 10, 11

---

