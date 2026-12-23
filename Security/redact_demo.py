"""Send support tickets to the LLM with PII masked, then put the real values back locally."""
from pii import detect, redact, restore
from llm import llm

tickets = open("data/tickets.txt").read()
masked, mapping = redact(tickets)

prompt = ("Summarise each support ticket in one line and say what action is needed. "
          "Keep placeholders like <NAME_1> exactly as written.\n\n" + masked)

leaked = [f["value"] for f in detect(tickets) if f["value"] in prompt]
print(f"PII values in original: {len(detect(tickets))}, still in prompt: {len(leaked)}")
assert not leaked, leaked

reply = llm.invoke(prompt).content
print("\n--- what the LLM saw ---\n" + masked)
print("\n--- LLM reply (placeholders) ---\n" + reply)
print("\n--- shown to our support agent (restored locally) ---\n" + restore(reply, mapping))