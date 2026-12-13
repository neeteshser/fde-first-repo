import json

from chunking import load_docs, fixed_chunks, recursive_chunks
from rag import build_vectorstore, retrieve

with open("golden.json") as f:
    golden = [q for q in json.load(f) if q["expected_pages"]]

docs = load_docs()
strategies = {
    "fixed": fixed_chunks(docs),
    "recursive": recursive_chunks(docs),
}

def score_question(store, item, k):
    sources = retrieve(store, item["question"], k=k)
    pages = [s["page"] for s in sources]
    expected = set(item["expected_pages"])
    found = set(pages) & expected

    return {
        "id": item["id"],
        "type": item["type"],
        "retrieved_pages": pages,
        "expected_pages": item["expected_pages"],
        "hit": 1 if found else 0,
        "precision": round(sum(p in expected for p in pages) / len(pages), 2),
        "recall": round(len(found) / len(expected), 2),
        "top_score": sources[0]["score"],
    }
    
def average(rows, key):
    return round(sum(r[key] for r in rows) / len(rows), 3)

results = {}
summary = []

for name, chunks in strategies.items():
    store = build_vectorstore(chunks, f"cmp-{name}")
    results[name] = {}
    for k in [3, 5]:
        rows = [score_question(store, item, k) for item in golden]
        results[name][k] = rows
        summary.append({
            "strategy": name, "k": k, "chunks": len(chunks),
            "hit": average(rows, "hit"),
            "precision": average(rows, "precision"),
            "recall": average(rows, "recall"),
            "top_score": average(rows, "top_score"),
        })

    with open(f"results_{name}.json", "w") as f:
        json.dump(results[name], f, indent=2)    
        
print(f"\n{'strategy':<10} {'k':>2} {'chunks':>6} {'Hit':>6} {'P':>6} {'R':>6} {'top':>6}")
for s in summary:
    print(f"{s['strategy']:<10} {s['k']:>2} {s['chunks']:>6} {s['hit']:>6} "
          f"{s['precision']:>6} {s['recall']:>6} {s['top_score']:>6}")

print("\nQuestions where the strategies differ (k=3):")
for f_row, r_row in zip(results["fixed"][3], results["recursive"][3]):
    if f_row["hit"] != r_row["hit"]:
        print(f"  {f_row['id']}: fixed got {f_row['retrieved_pages']}, "
              f"recursive got {r_row['retrieved_pages']}, "
              f"expected {f_row['expected_pages']}")        