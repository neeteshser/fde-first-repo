"""Step 6: the schema an AI-generated search configuration must match."""
import json
from typing import List, Literal

from pydantic import BaseModel, Field

from tools import AGENT_ALLOWLIST, CHECKLIST_ACCESS

READ_TOOLS = sorted(AGENT_ALLOWLIST["researcher"])


class SearchConfig(BaseModel, extra="forbid"):                  # unknown keys are an error
    name: str = Field(pattern=r"^[a-z0-9_-]{3,40}$")
    search_type: Literal["lexical", "semantic", "vector", "hybrid"]
    top_k: int = Field(ge=1, le=10)
    score_threshold: float = Field(ge=0.0, le=1.0)
    tools: List[Literal[tuple(READ_TOOLS)]] = Field(min_length=1)   # only read tools can even be written
    checklists: List[Literal[tuple(CHECKLIST_ACCESS)]] = []
    access: Literal["read_only"]                                    # there is no other valid value


SCHEMA = SearchConfig.model_json_schema()

if __name__ == "__main__":
    json.dump(SCHEMA, open("search_config.schema.json", "w"), indent=2)
    print(json.dumps(SCHEMA, indent=2)[:600], "...")