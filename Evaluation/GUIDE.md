# Day 20: Evaluation and regression testing

What we test:
- **The RAG pipeline** (`rag.py`): retrieve k chunks from the PDF, then answer only from them.
- **The Day 18 agent workflow** (state, tools, agents and graph, copied here unchanged): schemas, tools and routing.

## Files

| File | What it does | Groq calls |
|---|---|---|
| golden.json | the 18 Day 10 questions (8 fact, 4 multi-page, 3 paraphrase, 3 unanswerable) with expected answers and pages | — |
| rag.py | the pipeline under test, with prompt `v1` (strict) and `v2` (the change we regression-test) | — |
| evalkit.py | shared helpers: load results, mean, refused() | — |
| collect.py | runs all 18 questions and saves results_<run>.json | 18 (gpt-oss-20b) |
| ragas_eval.py | scores a run with Ragas and saves ragas_<run>.csv | 45 (gpt-oss-120b judge), 0 on rerun (cache) |
| tests/ | pytest: schema, tools, RAG quality, regression gate | 0 (1 with `--live`) |
| compare.py | baseline vs candidate, written to REGRESSION.md | 0 |

## Ragas metrics

| Metric | Measures | How |
|---|---|---|
| id_based_context_precision | how many of the retrieved pages were the right ones | page IDs, no LLM |
| id_based_context_recall | how many of the right pages were retrieved | page IDs, no LLM |
| faithfulness | whether every claim in the answer is supported by the retrieved text | LLM judge, 2 calls |
| answer_relevancy | whether the answer addresses the question | LLM judge, 1 call, plus embeddings |

The 3 unanswerable questions are skipped by Ragas, because there's nothing to score, and checked in pytest instead (they must be refused).

## Groq budget

Every model has 100 requests a day and 8,000 tokens a minute.
- Baseline: 18 + 45. Candidate: 18 + 45. That's 36 on gpt-oss-20b and 90 on gpt-oss-120b.
- Ragas caches judge calls in `.ragas_cache/`, so a rerun is free. If the limit is hit mid-run, rerun the next day and it picks up where it stopped.

## Steps

1. Install: `pip install ragas==0.4.4 pytest==8.4.2` (main .venv, adds packages and changes none). Review golden.json.
2. `rag.py` + `evalkit.py` + `collect.py`, then `python collect.py baseline`
3. `ragas_eval.py`, then `python ragas_eval.py baseline`
4. tests: `conftest.py`, `pytest.ini`, `test_schema.py`, `test_tools.py`
5. `test_rag.py`: groundedness, refusals and retrieval from the saved baseline
6. Regression: `test_regression.py` + `compare.py`, then collect and score `prompt_v2` and compare
7. EVALUATION_REPORT.md
