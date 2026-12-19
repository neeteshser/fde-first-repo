import os

import config
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
from knowledge import search
import logging
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)
if config.USE_OLLAMA:
    llm = LLM(model=f"ollama/{config.OLLAMA_MODEL}", base_url="http://localhost:11434", temperature=0)
else:
    # Groq speaks the OpenAI API, so CrewAI's built-in OpenAI provider works with Groq's URL
    llm = LLM(model=config.GROQ_MODEL, provider="openai",
              base_url="https://api.groq.com/openai/v1",
              api_key=os.environ["GROQ_API_KEY"], temperature=0)

TOOL_CALLS = []   # so we can see what the Researcher decided to search


MAX_SEARCHES = 4

@tool("search_documents")
def search_documents(query: str) -> str:
    """Search the search-technology guide (PDF). Input: a short query like
    'vector search'. Returns passages with page numbers."""
    if len(TOOL_CALLS) >= MAX_SEARCHES:
        return ("Search limit reached. Do not search again. "
                "Write your findings now using the results you already have.")
    TOOL_CALLS.append(query)
    return search(query)


# ---------- AGENTS: who they are ----------
analyst = Agent(
    role="Requirement Analyst",
    goal="Turn the user's request into a clear, structured specification",
    backstory="You turn vague requests into precise specs. You never invent requirements.",
    llm=llm, allow_delegation=False, verbose=False,
)
researcher = Agent(
    role="Researcher",
    goal="Find facts in the search guide that answer the spec's research questions",
    backstory="You only report what the guide says, always with page numbers.",
    tools=[search_documents], llm=llm, allow_delegation=False, verbose=False, max_iter=10,
)
reviewer = Agent(
    role="Reviewer",
    goal="Check the findings against the spec and write the final implementation recommendations",
    backstory="You are strict but fair. You flag anything not supported by the research.",
    llm=llm, allow_delegation=False, verbose=False,
)

# ---------- TASKS: what they do + handoffs ----------
analyze = Task(
    description=("User request: {request}\n\n"
                 "Write a specification with: Goal, Requirements (numbered), Constraints, "
                 "Research questions (2-3).\n"
                 "Only include requirements and constraints the user actually stated. Do not invent numbers."),
    expected_output="A short structured spec with the 4 sections.",
    agent=analyst,
)
research = Task(
    description=("Answer each research question from the spec. Call search_documents once per "
                 "research question (at most 3 calls), using short queries like 'semantic search'. "
                 "Then stop searching and write the findings. Only use facts from the search results, "
                 "with (page N). If the guide does not cover a question, say so."),
    expected_output="Findings per research question, each with page numbers.",
    agent=researcher,
    context=[analyze],                 # HANDOFF: gets the spec
)
review = Task(
    description=("Check the findings against the spec. Then write the final output with these sections:\n"
                 "Recommendations (numbered, each citing a page), "
                 "Requirement coverage (each requirement: covered / not covered), "
                 "Review verdict (APPROVED or NEEDS WORK, with issues)."),
    expected_output="Consolidated recommendations, coverage and verdict.",
    agent=reviewer,
    context=[analyze, research],       # HANDOFF: gets spec + findings
)

crew = Crew(agents=[analyst, researcher, reviewer],
            tasks=[analyze, research, review],
            process=Process.sequential, verbose=False)


def run(request: str) -> dict:
    TOOL_CALLS.clear()
    result = crew.kickoff(inputs={"request": request})
    return {"spec": analyze.output.raw,
            "research": research.output.raw,
            "final": result.raw,
            "tool_calls": list(TOOL_CALLS)}


if __name__ == "__main__":
    r = run("We run an online store. Users search by exact product names and also by "
            "vague descriptions like 'shoes for rainy days'. Recommend a search approach.")
    print("Researcher searched for:", r["tool_calls"])
    for key in ("spec", "research", "final"):
        print(f"\n===== {key.upper()} =====\n{r[key]}")