"""Small helpers shared by the tests and compare.py."""
import csv
import json
import os

REFUSAL = "I don't know: the document does not cover this."


class Missing(Exception):
    pass


def load_run(name):
    path = f"results_{name}.json"
    if not os.path.exists(path):
        raise Missing(f"{path} missing: run python collect.py {name}")
    return json.load(open(path))["rows"]


def load_scores(name):
    path = f"ragas_{name}.csv"
    if not os.path.exists(path):
        raise Missing(f"{path} missing: run python ragas_eval.py {name}")
    return {r["id"]: r for r in csv.DictReader(open(path))}


def mean(scores, metric):
    vals = [float(s[metric]) for s in scores.values() if s[metric]]
    return sum(vals) / len(vals)


def refused(answer):
    a = answer.lower()
    return REFUSAL.lower()[:12] in a or "don't know" in a