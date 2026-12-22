"""Regression gate: a candidate run must not be worse than the baseline."""
import os

import pytest

from evalkit import mean, refused

CANDIDATE = os.environ.get("CANDIDATE", "prompt_v2")
TOLERANCE = 0.05


@pytest.mark.parametrize("metric", ["id_based_context_recall", "faithfulness", "answer_relevancy"])
def test_metric_not_worse(metric, run_data):
    base, cand = run_data("scores", "baseline"), run_data("scores", CANDIDATE)
    b, c = mean(base, metric), mean(cand, metric)
    assert c >= b - TOLERANCE, f"{metric}: baseline {b:.3f} -> {CANDIDATE} {c:.3f}"


def test_refusals_not_worse(run_data):
    def correct(rows):
        return sum(refused(r["answer"]) == (r["type"] == "unanswerable") for r in rows)
    b, c = correct(run_data("run", "baseline")), correct(run_data("run", CANDIDATE))
    assert c >= b, f"correct refusal decisions: baseline {b} -> {CANDIDATE} {c}"