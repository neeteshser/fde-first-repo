import operator
from typing import Annotated, List, TypedDict


class State(TypedDict, total=False):
    # input
    request: str            # what the user asked
    demo: str               # test switch: "", "retriever_error" or "designer_timeout"

    # stage outputs (the handoffs)
    spec: dict              # analyst: request_type, objectives, constraints, topics
    queries: List[str]      # what the retriever should search next
    references: List[dict]  # retriever: page, score, text, source
    design: dict            # designer: solution, covered, missing_topics, refs_used

    # orchestration control
    next: str               # supervisor's decision
    steps: int              # how many agent steps so far (bounded loop)
    retrieval_rounds: int   # how many times we searched (bounded loop)
    retries: dict           # failures per agent, e.g. {"retriever": 1}
    started_at: float       # for the workflow timeout

    # output + logs
    final_output: str
    status: str             # complete / complete_with_gaps / partial / no_answer / off_topic / failed
    errors: Annotated[List[str], operator.add]   # every handled error
    trace: Annotated[List[str], operator.add]    # path taken, incl. supervisor decisions