# Evaluation report (day 20)

I built a repeatable test setup for my RAG pipeline and the Day 18 agent workflow. It has a golden dataset, Ragas scores, pytest checks, and a regression gate that compares any change against a baseline.

## Setup

- PDF: "Lexical vs. Semantic vs. Vector Search", 12 pages, 500-character chunks, Chroma, all-MiniLM-L6-v2
- RAG: top 3 chunks, answered by gpt-oss-20b (Groq), prompt v1 ("only the context, cite pages, else say I don't know")
- Judge: gpt-oss-120b, a bigger model than the one answering
- Ragas 0.4.4 and pytest 8.4.2, on Python 3.9

## Golden dataset

18 questions from Day 10 (golden.json): 8 fact, 4 multi-page, 3 paraphrased, and 3 the PDF can't answer. Each has an expected answer and expected pages. I changed one: q01 now expects pages 1 and 2, because Day 10 showed page 1 also answers it and the old golden set was too strict.

## Ragas results (baseline)

| Metric | Score | How it's measured |
|---|---|---|
| Context precision (pages) | 0.58 | retrieved pages vs expected pages, no LLM |
| Context recall (pages) | 0.66 | same |
| Faithfulness | 0.885 | judge checks each claim against the retrieved text |
| Answer relevancy | 0.846 | judge guesses the question, compared with embeddings |

By type, multi-page questions are the weakest (faithfulness 0.75, relevancy 0.71). Fact questions are strongest (faithfulness 0.94).

Retrieval is the main problem. 3 of 15 questions (q02, q08, q11) got none of the right pages. q11 then gave an honest "I don't know", because page 9 never came back. Day 10 had the same miss.

q14 and q15 have no faithfulness or relevancy score. Their judge calls ran out of retries under Groq's rate limit. Rerunning `ragas_eval.py baseline` after the daily reset fills them, and the cache means only those 2 get paid for.

## Pytest results

29 passed, 3 failed, 1 skipped (the live test, which needs `--live`).

| File | Checks | Result |
|---|---|---|
| test_schema.py | good Spec/Design pass; a wrong enum, a missing field, a wrong type and the Day 19 "wrapped like a schema" reply are rejected | 6/6, plus 1 live test (passed in a trial run, skipped here to save Groq calls) |
| test_tools.py | tool result shape and threshold, off-topic returns nothing, 11 supervisor routing cases, retriever passes every query and drops duplicates, a tool crash is caught | 16/16 |
| test_rag.py | refusals, retrieval hit rate, cited pages were retrieved, faithfulness | 5/6 |
| test_regression.py | prompt v2 vs baseline | 2/4 |

All the tool and schema tests run without an LLM, because the supervisor is rule-based. So they're free, fast and give the same result every time.

## Groundedness

Checked two ways:
- **Citations (no LLM):** every "(page N)" in an answer must be a page the model was given. All 18 passed, so no invented sources.
- **Faithfulness (judge):** average 0.885, which passes the 0.8 bar. One answer fell below 0.5: q11, which was a correct refusal (see below).

## Regression test

I changed only the prompt, from strict (v1) to a friendlier "helpful search expert, use the context where it helps" (v2). The details are in REGRESSION.md.

| | v1 | v2 |
|---|---|---|
| Faithfulness | 0.885 | 0.755 ❌ |
| Correct refusal decisions | 17/18 | 15/18 ❌ |
| Answer relevancy | 0.846 | 0.863 |
| Retrieval | same | same |
| Average answer length | 295 chars | 1,010 chars |

The gate failed v2, and it was right to. v2 answered all 3 unanswerable questions from general knowledge. It made up a Pinecone pricing table and answered "768" for BERT dimensions, which is true but not in the document. The answers got 3x longer and padded with things the PDF doesn't say. Relevancy went up, so v2 looked better if you only read that number or skimmed the answers. I kept v1.

## Evaluator limitations I hit

- **Ragas punishes honest refusals.** q11 said "I don't know" because retrieval failed, and got faithfulness 0 and relevancy 0. Without it, baseline faithfulness would be 0.96. This is why refusals are checked separately in pytest.
- **Good answers scored low.** q13 explained the synonym problem correctly, but got relevancy 0.34. q06 gave the right answer (RRF, page 6) but got faithfulness 0.5. Individual scores are noisy, so I trust averages and big changes more than single numbers.
- **The judge has its own limits.** 100 requests a day and 8,000 tokens a minute meant one full Ragas run (45 calls) took a big part of the daily budget, and 2 questions dropped out.
- **Checks without an LLM caught the most important things.** Page IDs, citations, refusal sentences and schemas are exact and free. They caught the v2 refusal problem without any judge.

## Recommendations

1. **Fix retrieval first.** It's the weakest part (recall 0.66, 3 total misses). Try k=5, or a hybrid with keyword search for terms like "Boolean", then rerun the gate to check it doesn't hurt faithfulness.
2. **Keep the strict prompt** and make the regression gate a habit: any prompt, model or chunking change runs `collect.py` + `ragas_eval.py` + `pytest` before it ships.
3. **Score refusals separately.** Leave correct refusals out of the faithfulness average, or mark them in the golden set, so honest "I don't know" answers stop dragging scores down.
4. **Add golden questions for the agent workflow:** a few requests with the expected route and status (e.g. off-topic → off_topic, vector store down → fallback), run end to end with `--live`.
5. **Human review for borderline cases.** Look at any question whose score changes by more than 0.3 between runs before trusting the number.
6. **Grow the golden set** to about 30 questions, with more multi-page ones, since that's where quality drops.
