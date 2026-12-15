import operator
from typing import Annotated, List, TypedDict


class GraphState(TypedDict):
    question: str          # what the user asked
    requirements: dict     # filled by intake: goal, topics, constraints, format
    queries: List[str]     # what retrieve should search for
    docs: List[dict]       # chunks found: page, score, content
    draft: str             # the latest answer from draft
    validation: dict       # the latest check result from validate
    attempts: int          # how many drafts so far
    final_answer: str      # filled by finalize or no_answer
    trace: Annotated[List[str], operator.add]   # path taken, e.g. ["intake", "retrieve", ...]
    demo_fail_once: bool   # test switch: force one validation failure
    human_action: str      # approve / reject / changes / invalid
    human_feedback: str    # what the reviewer typed
    review_rounds: int     # how many times a human has reviewed
    error: str             # last error message, "" if none
    error_count: int       # how many errors so far
    status: str            # approved / rejected / failed / no_answer
    demo_error_once: bool  # test switch: fake one LLM failure