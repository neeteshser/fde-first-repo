import json

from main import build_vectorstore, retrieve

K = 5

# 1. load the golden questions
with open("golden.json") as f:
    golden = json.load(f)

# 2. build the vector store once
vectorstore = build_vectorstore()

# 3. score every question
results = []

for item in golden:
    if not item["expected_pages"]:
        print(item["id"], "skipped (not in PDF)")
        continue

    _, sources = retrieve(vectorstore, item["question"], k=K)
    retrieved_pages = [src["page"] for src in sources]
    expected = set(item["expected_pages"])

    relevant_chunks = [p for p in retrieved_pages if p in expected]
    found_pages = set(retrieved_pages) & expected

    precision = len(relevant_chunks) / len(retrieved_pages)
    recall = len(found_pages) / len(expected)
    hit = 1 if found_pages else 0

    print(
        f"{item['id']} {item['type']:<11} got: {str(retrieved_pages):<12} "
        f"expected: {str(item['expected_pages']):<14} "
        f"P={precision:.2f} R={recall:.2f} Hit={hit}"
    )

    results.append({
        "id": item["id"],
        "type": item["type"],
        "question": item["question"],
        "retrieved_pages": retrieved_pages,
        "expected_pages": item["expected_pages"],
        "precision": round(precision, 2),
        "recall": round(recall, 2),
        "hit": hit,
    })


# 4. averages
def average(rows, key):
    return sum(row[key] for row in rows) / len(rows)


print("\n=== Averages (k =", K, ") ===")
print(f"{'ALL':<11} P={average(results, 'precision'):.2f} "
      f"R={average(results, 'recall'):.2f} Hit={average(results, 'hit'):.2f} (n={len(results)})")

by_type = {}
for row in results:
    by_type.setdefault(row["type"], []).append(row)

for qtype, rows in by_type.items():
    print(f"{qtype:<11} P={average(rows, 'precision'):.2f} "
          f"R={average(rows, 'recall'):.2f} Hit={average(rows, 'hit'):.2f} (n={len(rows)})")

# 5. save for later comparison (Step 7)
with open("results_retrieval.json", "w") as f:
    json.dump(results, f, indent=2)

print("\nSaved results_retrieval.json")