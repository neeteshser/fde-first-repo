# Sample runs – human approval

## 1. Approve straight away

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'approve'}`

**Status:** approved

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(attempt 1) -> validate(fail) -> human_review(approve) -> finalize

**Final:**

```
APPROVED RECOMMENDATIONS

Here are the implementation recommendations for adding search to support docs based on the context:

1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-powered search methods (such as BERT, text embeddings, and RAG) is recommended. This will ensure that the search engine can understand intent and provide relevant results even when users phrase queries differently (page 9).
2. **Implement semantic search**: As the support docs require context-aware search, semantic search (context-based search) is the best approach. This will enable the search engine to understand the meaning behind the user's query and provide relevant results (page 9).
3. **Use vector search for recommendations**: For recommending related documents or articles within the support docs, vector search (similarity-based search) is recommended. This will enable the search engine to find documents that are similar in meaning or context to the user's query (page 10).
4. **Integrate with AI-powered search engines**: To enhance the search results, integrate the search engine with AI-powered search engines like BERT, text embeddings, and RAG. This will enable the search engine to "think" like humans and provide more relevant results (page 10).
5. **Use a smart filter**: Implement a smart filter that merges the results from traditional and AI-powered search methods. This will ensure that the search results are highly relevant and optimized (page 5).

Note that since the request does not specify any specific infrastructure or infrastructure constraints, the above recommendations are based on the context provided.

(Note: validation still found issues: 1. The draft does not fully address the topic of search filtering. While it mentions the importance of a smart filter, it does not provide specific recommendations for how to implement one. Adding more detail on this topic would make the draft more comprehensive.; 2. The draft could benefit from more information on how to integrate the search engine with AI-powered search engines like BERT, text embeddings, and RAG. While it mentions the importance of this integration, it does not provide specific guidance on how to implement it. Adding more detail on this topic would make the draft more actionable.; 3. The draft does not fully address the topic of search suggestions. While it mentions the importance of vector search for recommendations, it does not provide specific recommendations for how to implement search suggestions. Adding more detail on this topic would make the draft more comprehensive.)

Sources: pages 1, 2, 5, 6, 9, 10
```

## 2. Request changes, then approve

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'changes', 'feedback': 'Keep it to 3 steps and focus on hybrid search.'}`

**Paused at `human_review` (round 2)**

Draft (first 300 chars):

> Based on the provided context, here are 3-6 numbered steps to add search to support docs:  1. Implement a hybrid search system that combines traditional keyword-based search with AI-powered search methods, such as BERT, text embeddings, and RAG. This will enable the search engine to understand inten

**Human:** `{'action': 'approve'}`

**Status:** approved

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(attempt 1) -> validate(fail) -> human_review(changes) -> draft(attempt 1) -> validate(pass) -> human_review(approve) -> finalize

**Final:**

```
APPROVED RECOMMENDATIONS

Based on the provided context, here are 3-6 numbered steps to add search to support docs:

1. Implement a hybrid search system that combines traditional keyword-based search with AI-powered search methods, such as BERT, text embeddings, and RAG. This will enable the search engine to understand intent and provide more relevant results. (Page 10)
2. Integrate a vector search engine, such as Google's Vector Database, to enhance the search experience and provide more accurate results. This will be particularly useful for recommendation engines and suggesting similar documents based on location and pricing. (Page 10)
3. Implement a smart filter that pulls from traditional and AI-powered search methods, merging and ranking the results to show the most relevant information. This will provide a more comprehensive search experience for users. (Page 5)
4. Consider implementing a search suggestion feature that uses vector search to provide users with relevant results based on their search query. This will enhance the user experience and provide more accurate results. (Page 6)
5. Ensure that the search engine is context-aware and understands the nuances of natural language, allowing it to provide more accurate results even when users phrase their queries differently. (Page 9)
6. Test the search system thoroughly to ensure that it is working as expected and providing the desired results. This will involve testing the system with different search queries and scenarios to ensure that it is robust and reliable.

Sources: pages 1, 2, 5, 6, 9, 10
```

## 3. Reject (no reason) -> stop

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'reject'}`

**Status:** rejected

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(attempt 1) -> validate(fail) -> human_review(reject) -> rejected

**Final:**

```
Recommendation was rejected by the reviewer. Nothing was implemented.
```

## 4. Reject with reason -> regenerate -> approve

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'reject', 'feedback': 'Too generic. Recommend vector search only.'}`

**Paused at `human_review` (round 2)**

Draft (first 300 chars):

> Based on the provided context, here are 3-6 numbered steps to add search to support docs:  1. Implement a vector search engine to support search suggestions and recommendations. This will enable the search engine to understand the intent behind the user's query and provide relevant results. (Page 10

**Human:** `{'action': 'approve'}`

**Status:** approved

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(attempt 1) -> validate(fail) -> human_review(reject) -> draft(attempt 1) -> validate(pass) -> human_review(approve) -> finalize

**Final:**

```
APPROVED RECOMMENDATIONS

Based on the provided context, here are 3-6 numbered steps to add search to support docs:

1. Implement a vector search engine to support search suggestions and recommendations. This will enable the search engine to understand the intent behind the user's query and provide relevant results. (Page 10)
2. Integrate the vector search engine with AI-powered search engines like BERT, text embeddings, and RAG to enhance search relevance and context understanding. This will allow the search engine to "think" like humans and find results based on meaning, not just words. (Page 10)
3. Use a smart filter to refine search results and merge the output from traditional and AI-powered search methods. This will provide a more comprehensive search experience for users. (Page 5)
4. Ensure that the search engine understands context and can handle variations in user queries. This can be achieved by using semantic search or context-based search, which is best suited for AI-powered search engines that understand intent. (Page 9)
5. Consider implementing a hybrid search approach that combines traditional keyword-based search with vector search and AI-powered search engines. This will provide a balance between speed and deep AI-driven understanding. (Page 6)
6. Test the search functionality to ensure it meets the requirements and provides relevant results. This will involve refining the search algorithm and fine-tuning the integration with AI-powered search engines.

Sources: pages 1, 2, 5, 6, 9, 10
```

## 5. LLM error retried + invalid input

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'maybe'}`

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'approve'}`

**Status:** approved

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(error) -> handle_error(1/2) -> draft(attempt 1) -> validate(fail) -> human_review(invalid: 'maybe') -> human_review(approve) -> finalize

**Final:**

```
APPROVED RECOMMENDATIONS

Here are the implementation recommendations for adding search to support docs based on the context:

1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-powered search methods (such as BERT, text embeddings, and RAG) is recommended. This will ensure that the search engine can understand intent and provide relevant results even when users phrase queries differently (page 9).
2. **Implement semantic search**: As the support docs require context-aware search, semantic search (context-based search) is the best approach. This will enable the search engine to understand the meaning behind the user's query and provide relevant results (page 9).
3. **Use vector search for recommendations**: For recommending related documents or articles within the support docs, vector search (similarity-based search) is recommended. This will enable the search engine to find documents that are similar in meaning or context to the user's query (page 10).
4. **Integrate with AI-powered search engines**: To enhance the search results, integrate the search engine with AI-powered search engines like BERT, text embeddings, and RAG. This will enable the search engine to "think" like humans and provide more relevant results (page 10).
5. **Use a smart filter**: Implement a smart filter that merges the results from traditional and AI-powered search methods. This will ensure that the search results are highly relevant and optimized (page 5).

Note that since the request does not specify any specific infrastructure or infrastructure constraints, the above recommendations are based on the context provided.

(Note: validation still found issues: 1. The draft does not fully address the topic of search filtering. While it mentions the importance of a smart filter, it does not provide specific recommendations for how to implement one. Adding more detail on this topic would make the draft more comprehensive.; 2. The draft could benefit from more information on how to integrate the search engine with AI-powered search engines like BERT, text embeddings, and RAG. While it mentions the importance of this integration, it does not provide specific guidance on how to implement it. Adding more detail on this topic would make the draft more actionable.; 3. The draft does not fully address the topic of search suggestions. While it mentions the importance of vector search for recommendations, it does not provide specific recommendations for how to implement search suggestions. Adding more detail on this topic would make the draft more comprehensive.)

Sources: pages 1, 2, 5, 6, 9, 10
```

## 6. Too many rounds -> rejected

**Paused at `human_review` (round 1)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs based on the context:  1. **Use a hybrid search approach**: Since the support docs require context-aware search and semantic understanding, a hybrid search approach that combines traditional keyword-based search with AI-po

**Human:** `{'action': 'changes', 'feedback': 'Shorter.'}`

**Paused at `human_review` (round 2)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs:  1. Implement a hybrid search system that combines traditional keyword-based search with AI-powered search methods, such as BERT, text embeddings, and RAG, to provide more relevant and optimized search results. 2. Integra

**Human:** `{'action': 'changes', 'feedback': 'Even shorter.'}`

**Paused at `human_review` (round 3)**

Draft (first 300 chars):

> Here are the implementation recommendations for adding search to support docs:  1. Integrate a vector search engine, such as Faiss or Annoy, to enable similarity-based search and improve relevance. This will allow users to search for keywords and get results that are relevant to their query, even if

**Human:** `{'action': 'changes', 'feedback': 'One line only.'}`

**Status:** rejected

**Path:** intake -> retrieve(5 queries, 10 docs) -> draft(attempt 1) -> validate(fail) -> human_review(changes) -> draft(attempt 1) -> validate(pass) -> human_review(changes) -> draft(attempt 1) -> validate(pass) -> human_review(changes) -> rejected

**Final:**

```
Recommendation was rejected by the reviewer. Nothing was implemented.
```

## 7. Off-topic -> no answer, no review

**Status:** no_answer

**Path:** intake -> retrieve(2 queries, 0 docs) -> no_answer

**Final:**

```
I don't have information about this in the document.
```
