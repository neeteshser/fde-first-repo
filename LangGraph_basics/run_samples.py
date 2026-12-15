from graph import app

SAMPLES = [
    ("Simple question", "What is semantic search?", False),
    ("Multi-topic, table", "Compare lexical, semantic and vector search in a table, "
                           "and say which is easiest to set up.", False),
    ("Partly off-topic", "What is vector search, and how much does Pinecone cost per month?", False),
    ("Off-topic", "Who won the 2022 FIFA World Cup?", False),
    ("Retry demo (forced fail)", "What is vector search?", True),
]

lines = ["# Sample execution results\n"]

for label, question, demo in SAMPLES:
    print(f"running: {label}")
    result = app.invoke({"question": question, "demo_fail_once": demo})

    lines.append(f"## {label}\n")
    lines.append(f"**Question:** {question}\n")
    lines.append(f"**Path:** {' → '.join(result['trace'])}\n")

    if result.get("requirements"):
        r = result["requirements"]
        lines.append(f"**Intake:** topics {r['topics']}, format `{r['output_format']}`, "
                     f"constraints {r['constraints'] or 'none'}\n")

    if result.get("validation"):
        v = result["validation"]
        lines.append(f"**Last validation:** passed={v['passed']} "
                     f"(grounded={v['grounded']}, complete={v['complete']}, "
                     f"format={v['follows_format']}), issues: {v['issues'] or 'none'}\n")

    lines.append(f"**Answer:**\n\n{result['final_answer']}\n")
    lines.append("---\n")

with open("SAMPLE_RESULTS.md", "w") as f:
    f.write("\n".join(lines))

print("Saved to SAMPLE_RESULTS.md")