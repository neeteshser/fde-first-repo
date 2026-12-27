import operator
from typing import Annotated, List, TypedDict


class State(TypedDict, total=False):
    # input
    request: str            # what the user asked
    request_id: str         # unique id: in every log line, error and the final answer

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
    answer: str             # just the answer text (the API returns it on its own)
    status: str             # complete / complete_with_gaps / partial / no_answer / off_topic / fallback
    errors: Annotated[List[dict], operator.add]  # every handled error: agent, kind, message
    trace: Annotated[List[str], operator.add]    # path taken, incl. supervisor decisions
