import json
import re

from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage

from tools import llm, search_documents, parse_requirements

MAX_STEPS = 6

TOOLS = {
    "search_documents": search_documents,
    "parse_requirements": parse_requirements,
}

agent_llm = llm.bind_tools(list(TOOLS.values()))

SYSTEM_PROMPT = """You are a research assistant for a PDF about lexical, semantic and vector search.

How to work:
1. If the request asks more than one thing, or asks for a specific format, ALWAYS call parse_requirements first. Then search each topic it returns.
2. Call search_documents once for each topic you need. Use short queries.
3. Answer only from the search results. Do not use your own knowledge.
4. If a search returns "No relevant information found", say that part is not in the document.
5. For ANY factual question, ALWAYS call search_documents first, even if you think you know the answer. Only greetings and small talk skip tools.
6. End your answer with "Sources:" and the pages you used.
Follow the answer format the user asked for."""


def run_agent(user_input, verbose=True):
    messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage(user_input)]
    state = {"requirements": None, "searches": [], "sources": set(), "steps": 0}

    for step in range(1, MAX_STEPS + 1):
        state["steps"] = step

        # 1. REASON: the LLM looks at everything so far and decides
        response = agent_llm.invoke(messages)
        messages.append(response)

        # 2. DONE? no tool calls means this is the final answer
        if not response.tool_calls:
            return response.content, state

        # 3. ACT: run each tool the LLM asked for
        for call in response.tool_calls:
            name, args = call["name"], call["args"]
            if verbose:
                print(f"  step {step}: {name}({args})")

            tool = TOOLS.get(name)
            result = tool.invoke(args) if tool else f"Unknown tool: {name}"

            # 4. OBSERVE: update state and give the result back to the LLM
            if name == "parse_requirements":
                state["requirements"] = json.loads(result)
            elif name == "search_documents":
                state["searches"].append(args["query"])
                pages = re.findall(r"\[page (\d+)", result)
                state["sources"].update(int(p) for p in pages)

            messages.append(ToolMessage(content=result, tool_call_id=call["id"]))

    return "Stopped: reached the step limit without a final answer.", state


if __name__ == "__main__":
    print("Ask a question (type 'exit' to quit)")
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in ("exit", "quit"):
            break
        if not q:
            continue
        answer, state = run_agent(q)
        print(f"\nAgent: {answer}")
        print(f"\n(steps: {state['steps']} | searches: {state['searches']} "
              f"| pages: {sorted(state['sources'])})")