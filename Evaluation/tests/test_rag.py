"""RAG quality on the golden set, from the saved baseline run (no API calls)."""
import re

import pytest

from evalkit import mean, refused

RUN = "baseline"


@pytest.fixture
def rows(run_data):
    return run_data("run", RUN)


@pytest.fixture
def scores(run_data):
    return run_data("scores", RUN)


def test_unanswerable_questions_are_refused(rows):
    bad = [r["id"] for r in rows if r["type"] == "unanswerable" and not refused(r["answer"])]
    assert not bad, f"answered instead of refusing: {bad}"


def test_answerable_questions_are_not_refused(rows):
    bad = [r["id"] for r in rows if r["type"] != "unanswerable" and refused(r["answer"])]
    assert len(bad) <= 1, f"refused but the PDF has the answer: {bad}"


def test_retrieval_hit_rate(rows):
    answerable = [r for r in rows if r["expected_pages"]]
    hits = [r for r in answerable if set(r["expected_pages"]) & {c["page"] for c in r["contexts"]}]
    assert len(hits) / len(answerable) >= 0.7, f"hit rate {len(hits)}/{len(answerable)}"


def test_cited_pages_were_retrieved(rows):
    # groundedness without an LLM: every (page N) the answer cites must be a page we gave it
    bad = {}
    for r in rows:
        cited = {int(p) for p in re.findall(r"page\s*(\d+)", r["answer"], flags=re.I)}
        extra = cited - {c["page"] for c in r["contexts"]}
        if extra:
            bad[r["id"]] = sorted(extra)
    assert not bad, f"cites pages it never saw: {bad}"


def test_mean_faithfulness(scores):
    assert mean(scores, "faithfulness") >= 0.8


def test_no_unfaithful_answers(scores):
    bad = {i: round(float(s["faithfulness"]), 2) for i, s in scores.items()
           if s["faithfulness"] and float(s["faithfulness"]) < 0.5}
    assert not bad, f"answers mostly not supported by the context: {bad}"