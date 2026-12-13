# RAG v1 notes

## Setup

Same 12-page PDF as before. Embeddings are all-MiniLM-L6-v2, stored in Chroma (cosine). The LLM is gpt-oss-20b on Groq, and rag.py can switch to llama3.2 on Ollama. I tested with 15 questions answered in the PDF and 8 that aren't (off-topic or tricky ones).

## Chunking: fixed vs recursive

Both use chunk size 500. Fixed cuts every 500 characters. Recursive cuts at paragraphs and lines, with 100 characters of overlap.

| strategy | k | chunks | hit | precision | recall |
|---|---|---|---|---|---|
| fixed | 3 | 43 | 0.80 | 0.42 | 0.64 |
| recursive | 3 | 50 | 0.80 | 0.49 | 0.62 |
| fixed | 5 | 43 | 0.93 | 0.37 | 0.83 |
| recursive | 5 | 50 | 0.93 | 0.44 | 0.85 |

Fixed chunks get cut mid-word. Recursive got better precision, but hit rate was the same for both. I'm using recursive, though the difference is small on a doc this size. k=5 helped both strategies.

## No-answer

There are 2 checks: refuse if the best score is below the threshold, and the prompt tells the LLM to say NO_ANSWER if the answer isn't in the context.

| threshold | answered ok | wrongly refused | refused ok | hallucinated |
|---|---|---|---|---|
| 0.2 | 12 | 3 | 8 | 0 |
| 0.3 | 11 | 4 | 8 | 0 |
| 0.4 | 12 | 3 | 8 | 0 |

There were no hallucinations. Off-topic questions score about 0.08, so check 1 stops them. Tricky ones like "when was vector search invented" scored about 0.5, and only check 2 caught them, so I need both. Most wrong refusals were comparison questions where the answer is spread over several pages. I picked 0.2.

## Sources

Every answer shows the page, score and a snippet of each chunk used:

```
Q: What is vector search?
A: Vector search converts text into vectors and finds the closest matches...
   - page 3 (score 0.673): 3. Vector Search (Similarity-Based Search)...
   - page 10 (score 0.587): BERT boost search relevance...
```

## Issues and next steps

- Scores were negative at first. Switching Chroma to cosine fixed it.
- I hit Groq's rate limit, so I added retries and the Ollama option.
- Next: k=5 for comparison questions, try semantic chunking, and add more test questions.
