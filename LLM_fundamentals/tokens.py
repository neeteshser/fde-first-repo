from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")


def prompt_tokens(text):
    r = client.chat.completions.create(
        model="llama3.2",
        messages=[{"role": "user", "content": text}],
        max_tokens=1,  # we only care about the prompt side
    )
    return r.usage.prompt_tokens


# The chat template wraps every message in special tokens; measure that once and subtract it.
overhead = prompt_tokens("")

samples = {
    "English": "Our customer service team is available every day to help you with your order.",
    "Hindi": "हमारी ग्राहक सेवा टीम आपके ऑर्डर में आपकी मदद के लिए हर दिन उपलब्ध है।",
    "French": "Notre équipe du service client est disponible tous les jours pour vous aider avec votre commande.",
    "Python": "def total(items):\n    return sum(i['price'] * i['qty'] for i in items if i['qty'] > 0)",
}

print(f"template overhead: {overhead} tokens\n")
print(f"{'sample':<8} {'words':>5} {'chars':>5} {'tokens':>6} {'tok/word':>8}")
for name, text in samples.items():
    words = len(text.split())
    tokens = prompt_tokens(text) - overhead
    print(f"{name:<8} {words:>5} {len(text):>5} {tokens:>6} {tokens / words:>8.2f}")
