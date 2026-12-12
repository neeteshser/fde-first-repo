# RAG Evaluation Report

I tested my RAG pipeline with 18 questions about the PDF "Lexical vs. Semantic vs. Vector Search".

## Setup

- PDF: 12 pages, loaded with PyPDFLoader
- Chunks: 500 characters, 100 overlap
- Embeddings: all-MiniLM-L6-v2
- Vector DB: Chroma
- Chunks retrieved per question (k): 3
- Answer model: gpt-oss-20b (Groq)
- Judge model: gpt-oss-120b (Groq)

Questions (golden.json): 8 simple facts, 4 that need more than one page, 3 written in different words than the PDF, and 3 that the PDF can't answer.

## Results

Retrieval (15 questions, the 3 unanswerable ones are skipped):

| Type | Precision | Recall | Hit |
|---|---|---|---|
| All | 0.49 | 0.62 | 0.80 |
| fact | 0.46 | 0.58 | 0.75 |
| multi_page | 0.50 | 0.54 | 0.75 |
| paraphrase | 0.56 | 0.83 | 1.00 |

Answers (18 questions, score 1 to 5):

| Type | Faithfulness | Relevancy | Correctness |
|---|---|---|---|
| All | 4.83 | 4.78 | 4.06 |
| fact | 5.00 | 4.88 | 4.12 |
| multi_page | 4.25 | 4.25 | 2.50 |
| paraphrase | 5.00 | 5.00 | 5.00 |
| unanswerable | 5.00 | 5.00 | 5.00 |

In short: the model almost never makes things up, but answers that need several parts of the PDF are often incomplete.

## Failed questions

| Question | What went wrong |
|---|---|
| q01 lexical search | Search returned page 1, not page 2. But page 1 also explains it, so the answer was fine. My golden set was too strict. |
| q02 lexical limitations | Search missed page 2. The answer missed one point. |
| q06 ranking algorithm | Right pages found, but the answer left out "semantic re-ranking". |
| q07 difficulty levels | Right pages found, but not the right chunks. The answer said "not stated" for two types. |
| q09 speed comparison | The chunk was cut in the middle of the list. The model guessed the rest. |
| q11 when to use semantic search | Search missed page 9. The model said the answer wasn't there. |
| q12 vector search use cases | Search picked the wrong part of the PDF, so the answer missed two use cases. |

## What I noticed

1. Page 1 (the intro) comes back in 11 of 18 searches. It talks about everything, so it matches almost every question.
2. Checking by page number is not enough. In q07 and q09 the page was right but the chunk was wrong.
3. The PDF has many short lists. 500-character chunks often cut a list in half.
4. k=3 is too small for questions that need 2 or more sections.
5. When search fails, the model says "I don't know". That looks honest, but it's still a wrong answer.
6. Questions in different words worked well. The embeddings understand meaning.
7. The model said "not in the document" for all 3 unanswerable questions, even though my prompt doesn't ask for that.

## Judge check

I read some answers myself. I agree with the low scores for q07, q09, q11 and q12. For q01 the judge was right and my golden set was wrong.

## How to improve

1. Retrieve more chunks: k=5 instead of 3.
2. Bigger chunks (about 1000 characters) or split by heading, so lists stay together.
3. Tell the model in the prompt: "If the answer is not in the context, say you don't know. Don't guess."
4. Add page 1 to the expected pages for q01.
5. Try hybrid search (keyword + vector) or a re-ranker so the intro page doesn't win every time.

I'll test one change at a time and compare with the numbers above.

## Test: k=3 vs k=5

I changed only k from 3 to 5 and ran both scripts again.

| Metric | k=3 | k=5 |
|---|---|---|
| Precision | 0.49 | 0.44 |
| Recall | 0.62 | 0.85 |
| Hit | 0.80 | 0.93 |
| Faithfulness | 4.83 | 5.00 |
| Correctness | 4.06 | 4.61 |
| Multi-page correctness | 2.50 | 4.50 |

What changed:

- Fixed: q06, q09 and q11. q11 now finds page 9, and q09 no longer guesses.
- A bit better: q07 and q12, but they are still incomplete. This looks like a chunking problem, not a k problem.
- q02 still misses page 2.
- Precision went down a little because 5 chunks bring more noise. That was expected.
- q01 dropped from 5 to 4 in correctness. It's a small change and could just be the judge.

My decision: keep k=5. It fixed most of the multi-page problems. The cost is longer prompts.

Next I'd try bigger chunks (idea 2) to fix q07 and q12.
