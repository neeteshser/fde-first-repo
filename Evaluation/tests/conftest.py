import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)                       # tools.py loads search_guide.pdf by relative path


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", help="run tests that call the real LLM")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--live"):
        skip = pytest.mark.skip(reason="needs --live (calls Groq)")
        for item in items:
            if "live" in item.keywords:
                item.add_marker(skip)


@pytest.fixture
def run_data():
    """load_run / load_scores that skip the test (instead of failing) when a file is missing."""
    from evalkit import Missing, load_run, load_scores

    def get(kind, name):
        try:
            return (load_run if kind == "run" else load_scores)(name)
        except Missing as e:
            pytest.skip(str(e))
    return get