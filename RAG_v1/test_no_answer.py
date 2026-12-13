import json

import rag
from chunking import load_docs, recursive_chunks

with open("golden.json") as f:
    golden = json.load(f)

in_doc = [q["question"] for q in golden if q["expected_pages"]]
out_doc = [q["question"] for q in golden if not q["expected_pages"]]
out_doc += [
    "What is the capital of France?",
    "Who won the 2022 FIFA World Cup?",
    "When was vector search invented?",
    "Which vector database is the fastest?",
    "What is the pricing of Elasticsearch?",
]

store = rag.build_vectorstore(recursive_chunks(load_docs()), "noans-recursive")


def run(threshold):
    rag.THRESHOLD = threshold
    counts = {"answered_ok": 0, "false_refusal": 0,
              "refused_ok": 0, "hallucination": 0,
              "guard1": 0, "guard2": 0}
    details = []

    for should_answer, questions in [(True, in_doc), (False, out_doc)]:
        for q in questions:
            r = rag.answer(store, q)

            if should_answer and not r["refused"]:
                outcome = "answered_ok"
            elif should_answer and r["refused"]:
                outcome = "false_refusal"
            elif not should_answer and r["refused"]:
                outcome = "refused_ok"
            else:
                outcome = "hallucination"
            counts[outcome] += 1

            if r["reason"] == "low_score":
                counts["guard1"] += 1
            elif r["reason"] == "llm_no_answer":
                counts["guard2"] += 1

            details.append({"question": q, "should_answer": should_answer,
                            "outcome": outcome, "reason": r["reason"],
                            "answer": r["answer"]})
    return counts, details

all_details = {}
print(f"\n{'thresh':>6} {'ans_ok':>7} {'false_ref':>9} {'ref_ok':>7} {'halluc':>7} {'g1':>4} {'g2':>4}")

for t in [0.2, 0.3, 0.4]:
    counts, details = run(t)
    all_details[t] = details
    print(f"{t:>6} {counts['answered_ok']:>7} {counts['false_refusal']:>9} "
          f"{counts['refused_ok']:>7} {counts['hallucination']:>7} "
          f"{counts['guard1']:>4} {counts['guard2']:>4}")

with open("no_answer_results.json", "w") as f:
    json.dump(all_details, f, indent=2)

print("\nMistakes at 0.3:")
for d in all_details[0.3]:
    if d["outcome"] in ("false_refusal", "hallucination"):
        print(f"  [{d['outcome']}] {d['question']}")
        print(f"     -> {d['answer'][:100]}")