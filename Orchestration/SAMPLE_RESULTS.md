# Sample results: Day 18 orchestration

Model: Groq gpt-oss-20b. Limits: 10 steps, 2 retrieval rounds, 180s workflow, 45s per LLM call, 1 retry per agent.

| # | Case | Status | Steps | Rounds | Errors | Time |
|---|---|---|---|---|---|---|
| 1 | Design: normal path | failed | 2 | 0 | 2 | 2s |
| 2 | Question: normal path | complete | 3 | 1 | 0 | 9s |
| 3 | Off-topic | off_topic | 1 | 0 | 0 | 1s |
| 4 | Retriever crash -> fallback | complete | 6 | 1 | 3 | 3s |
| 5 | Designer timeout -> partial | failed | 2 | 0 | 2 | 0s |

## 1. Design: normal path

**Request:** We run an online store. Users search by exact product names and also by vague descriptions like 'shoes for rainy days'. Recommend a search approach.

**Path:**
```
supervisor -> analyst (need spec)
analyst(ERROR)
supervisor -> analyst (need spec)
analyst(ERROR)
supervisor -> finalize (analyst failed)
finalize
```

**Final output:**
```
STATUS: failed

Could not understand the request.

Errors handled: analyst: BadRequestError: Error code: 400 - {'error': {'message': "Failed to validate JSON. Please adjust your prompt. See 'failed_generation' for more details.", 'type': 'invalid_request_error', 'code': 'json_validate_failed', 'failed_generation': ''}}; analyst: BadRequestError: Error code: 400 - {'error': {'message': "Failed to validate JSON. Please adjust your prompt. See 'failed_generation' for more details.", 'type': 'invalid_request_error', 'code': 'json_validate_failed', 'failed_generation': ''}}
```

## 2. Question: normal path

**Request:** What is the difference between semantic and vector search?

**Path:**
```
supervisor -> analyst (need spec)
analyst(question)
supervisor -> retriever (need references)
retriever(vector, 8 refs)
supervisor -> designer (need design)
designer(0 gaps)
supervisor -> finalize (done)
finalize
```

**Final output:**
```
STATUS: complete

Semantic search uses NLP and large language models to convert text into embeddings, recognizing synonyms, intent, and context, but it is slower and relies on machine learning (page 3, page 4). Vector search embeds text, images, or other modalities into high‑dimensional vectors and retrieves the nearest vectors using cosine or Euclidean similarity, enabling pattern matching across modalities (page 8, page 10). Thus, semantic search focuses on meaning within language, while vector search focuses on similarity in vector space across multiple data types (page 4).

References:
- page 4 (vector, 0.669): or context. “Car” and “Automobile” are seen as different words. Semantic Search → Recogniz...
- page 3 (vector, 0.664): 2. Semantic Search (Context-Based Search) Instead of just matching words, semantic search ...
- page 4 (vector, 0.643): Lexical vs. Semantic vs. Vector Search Now that we’ve explored how lexical search, semanti...
- page 3 (vector, 0.646): Search) This is where search gets really smart. Vector search doesn’t just find words—it f...
- page 10 (vector, 0.566): engines (e.g., Netflix, Amazon) Companies are moving to vector databases like Pinecone, FA...
- page 8 (vector, 0.547): Vector Search (Similarity-Based Search) What you need to know: Vector indexing and search ...
- page 1 (vector, 0.772): with massive amounts of information. Whether it’s an e-commerce website, an enterprise kno...
- page 1 (vector, 0.75): Lexical vs. Semantic vs. Vector Search: Which One Delivers the Best Results? Think about h...
```

## 3. Off-topic

**Request:** Recommend a good pizza recipe.

**Path:**
```
supervisor -> analyst (need spec)
analyst(off_topic)
supervisor -> finalize (off topic)
finalize
```

**Final output:**
```
STATUS: off_topic

This request is outside the search-technology knowledge base.
```

## 4. Retriever crash -> fallback

**Request:** What is vector search?  (demo: `retriever_error`)

**Path:**
```
supervisor -> analyst (need spec)
analyst(question)
supervisor -> retriever (need references)
retriever(ERROR)
supervisor -> retriever (retry)
retriever(ERROR)
supervisor -> retriever_fallback (vector search failed)
retriever_fallback(keyword, 8 refs)
supervisor -> designer (need design)
designer(ERROR)
supervisor -> designer (retry)
designer(0 gaps)
supervisor -> finalize (done)
finalize
```

**Final output:**
```
STATUS: complete

Vector search is a search method that finds results based on similarity rather than specific keywords, using vector indexing and embeddings to capture meaning (page 5). It works with images, videos, voice, and recommendation engines, enabling fast, real‑time search (page 10, page 11). Unlike lexical search, which matches exact words, vector search compares high‑dimensional vectors representing semantic content, allowing it to retrieve relevant results even when wording differs (page 1, page 5).

References:
- page 1 (keyword, 2): Lexical vs. Semantic vs. Vector Search: Which One Delivers the Best Results? Think about h...
- page 1 (keyword, 2): doesn’t understand meaning. If you search for “affordable laptops,” a traditional full-tex...
- page 1 (keyword, 2): with massive amounts of information. Whether it’s an e-commerce website, an enterprise kno...
- page 5 (keyword, 3): Accuracy of Search Results Lexical Search → Good for exact matches but fails when users ph...
- page 10 (keyword, 3): AI responses by merging search with generative AI. This means search engines can now “thin...
- page 11 (keyword, 3): AI models will enable real-time search, cutting search times from seconds to milliseconds,...
- page 4 (keyword, 4): due to machine learning search algorithms. Needs large language models (LLMs) to process q...
- page 1 (keyword, 3): contain those exact words, ignoring pages that use synonyms like “budget-friendly notebook...

Errors handled: retriever: ConnectionError: Demo: vector store unavailable; retriever: ConnectionError: Demo: vector store unavailable; designer: OutputParserException: Failed to parse Design from completion {"description": "", "properties": {"covered": ["Explain what vector search is."], "missing_topics": [], "solution": "Vector search is a search technique that represents data as high-dimensional vectors and retrieves results based on similarity rather than exact keyword matches (page 5). It relies on vector indexing and specialized vector databases such as FAISS, Pinecone, or ChromaDB to compute similarity scores quickly (page 10). This approach enables semantic retrieval across diverse media\u2014including images, videos, voice, and recommendation engines\u2014making it more than just text search (page 10)."}}. Got: 3 validation errors for Design
solution
  Field required [type=missing, input_value={'description': '', 'prop...ext search (page 10).'}}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/missing
covered
  Field required [type=missing, input_value={'description': '', 'prop...ext search (page 10).'}}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/missing
missing_topics
  Field required [type=missing, input_value={'description': '', 'prop...ext search (page 10).'}}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.13/v/missing
For troubleshooting, visit: https://python.langchain.com/docs/troubleshooting/errors/OUTPUT_PARSING_FAILURE 
```

## 5. Designer timeout -> partial

**Request:** What is vector search?  (demo: `designer_timeout`)

**Path:**
```
supervisor -> analyst (need spec)
analyst(ERROR)
supervisor -> analyst (need spec)
analyst(ERROR)
supervisor -> finalize (analyst failed)
finalize
```

**Final output:**
```
STATUS: failed

Could not understand the request.

Errors handled: analyst: RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `openai/gpt-oss-20b` in organization `org_01m9dmr7fve46a9hnrfqdna883` service tier `on_demand` on requests per day (RPD): Limit 100, Used 100, Requested 1. Please try again in 14m24s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'requests', 'code': 'rate_limit_exceeded'}}; analyst: RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `openai/gpt-oss-20b` in organization `org_01m9dmr7fve46a9hnrfqdna883` service tier `on_demand` on requests per day (RPD): Limit 100, Used 100, Requested 1. Please try again in 14m24s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'requests', 'code': 'rate_limit_exceeded'}}
```
