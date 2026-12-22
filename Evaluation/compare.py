"""Baseline vs candidate, per metric and per question -> REGRESSION.md"""
import sys

from evalkit import load_run, load_scores, mean, refused

base_name, cand_name = "baseline", (sys.argv[1] if len(sys.argv) > 1 else "prompt_v2")
base, cand = load_scores(base_name), load_scores(cand_name)
METRICS = ["id_based_context_precision", "id_based_context_recall", "faithfulness", "answer_relevancy"]

md = [f"# Regression: {base_name} vs {cand_name}", "",
      "| Metric | Baseline | Candidate | Change |", "|---|---|---|---|"]
for m in METRICS:
    b, c = mean(base, m), mean(cand, m)
    flag = " ⚠️" if c < b - 0.05 else ""
    md.append(f"| {m} | {b:.3f} | {c:.3f} | {c - b:+.3f}{flag} |")

rb, rc = load_run(base_name), load_run(cand_name)
ok = lambda rows: sum(refused(r["answer"]) == (r["type"] == "unanswerable") for r in rows)
md.append(f"| correct refusal decisions | {ok(rb)}/{len(rb)} | {ok(rc)}/{len(rc)} | {ok(rc) - ok(rb):+d} |")
avg_len = lambda rows: sum(len(r["answer"]) for r in rows) / len(rows)
md.append(f"| avg answer length (chars) | {avg_len(rb):.0f} | {avg_len(rc):.0f} | |")

md += ["", "## Questions that got worse (faithfulness drop > 0.2, or refusal changed)", ""]
worse = []
for b_row, c_row in zip(rb, rc):
    i = b_row["id"]
    if i in base and i in cand and base[i]["faithfulness"] and cand[i]["faithfulness"]:
        d = float(cand[i]["faithfulness"]) - float(base[i]["faithfulness"])
        if d < -0.2:
            worse.append(f"- {i} ({b_row['type']}): faithfulness {float(base[i]['faithfulness']):.2f} -> "
                         f"{float(cand[i]['faithfulness']):.2f}")
    if refused(b_row["answer"]) != refused(c_row["answer"]):
        worse.append(f"- {i} ({b_row['type']}): refused {refused(b_row['answer'])} -> {refused(c_row['answer'])}")
md += worse or ["- none"]
open("REGRESSION.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))