from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

# Fictional policy: the model cannot know this from training. Swap in the handout's text if you have it.
POLICY = """Acme Corp Refund Policy (effective 1 March 2026)
- Customers may return unopened products within 21 days of delivery for a full refund.
- Opened products may be returned within 10 days for store credit only, minus a 15% restocking fee.
- Refunds are issued to the original payment method within 5 business days of receiving the return.
- Clearance items marked "Final Sale" cannot be returned.
- Acme Plus members get 45 days for unopened returns and no restocking fee."""

QUESTION = "I'm an Acme Plus member and opened my blender 8 days ago. Can I return it, and what will I get back?"


def ask(content):
    r = client.chat.completions.create(
        model="llama3.2",
        messages=[{"role": "user", "content": content}],
        temperature=0,
        max_tokens=200,
    )
    return r.choices[0].message.content


print("=== 1. No context ===")
print(ask(QUESTION))

print("\n=== 2. Grounded: policy pasted into the user message ===")
print(ask(
    "Answer using only the policy below. If the policy does not cover it, say so.\n\n"
    f"<policy>\n{POLICY}\n</policy>\n\n"
    f"Question: {QUESTION}"
))
