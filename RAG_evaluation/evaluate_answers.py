import json
import re
import time

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from main import build_vectorstore, retrieve, generate_answer

K = 5

# 1. the judge: a second, bigger LLM that grades the answers
judge_llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)

judge_prompt = PromptTemplate.from_template(
    """
You are grading the answer of a RAG system. Score each item from 1 (bad) to 5 (perfect).

faithfulness: Is every claim in the ANSWER supported by the CONTEXT?
  5 = everything is in the context, 1 = mostly invented.
  An answer that says the information is not available counts as faithful.
relevancy: Does the ANSWER directly address the QUESTION?
correctness: Does the ANSWER agree with the EXPECTED ANSWER?
  If the expected answer is "I don't know", give 5 only if the answer also
  says the information is not in the document.

Return ONLY JSON, like:
{{"faithfulness": 5, "relevancy": 4, "correctness": 3, "reason": "one short sentence"}}

QUESTION: {question}

CONTEXT:
{context}

ANSWER:
{answer}

EXPECTED ANSWER:
{expected}
"""
)

judge_chain = judge_prompt | judge_llm | StrOutputParser()


def judge(question, context, answer, expected):
    raw = judge_chain.invoke({
        "question": question,
        "context": context,
        "answer": answer,
        "expected": expected,
    })
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(match.group(0))


# 2. load golden questions and build the vector store once
with open("golden.json") as f:
    golden = json.load(f)

vectorstore = build_vectorstore()

# 3. answer and grade every question (including the unanswerable ones)
results = []

for item in golden:
    context_text, sources = retrieve(vectorstore, item["question"], k=K)
    answer = generate_answer(context_text, item["question"])
    scores = judge(item["question"], context_text, answer, item["expected_answer"])

    print(
        f"{item['id']} {item['type']:<12} "
        f"F={scores['faithfulness']} R={scores['relevancy']} C={scores['correctness']}  "
        f"{scores['reason']}"
    )

    results.append({
        "id": item["id"],
        "type": item["type"],
        "question": item["question"],
        "expected_answer": item["expected_answer"],
        "answer": answer,
        "retrieved_pages": [src["page"] for src in sources],
        **scores,
    })

    time.sleep(1)  # be gentle with Groq's rate limit


# 4. averages
def average(rows, key):
    return sum(row[key] for row in rows) / len(rows)


def print_row(label, rows):
    print(f"{label:<12} F={average(rows, 'faithfulness'):.2f} "
          f"R={average(rows, 'relevancy'):.2f} C={average(rows, 'correctness'):.2f} (n={len(rows)})")


print("\n=== Averages (1-5) ===")
print_row("ALL", results)

by_type = {}
for row in results:
    by_type.setdefault(row["type"], []).append(row)

for qtype, rows in by_type.items():
    print_row(qtype, rows)

# 5. save answers + scores, so you can read them and compare later
with open("results_answers.json", "w") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("\nSaved results_answers.json")