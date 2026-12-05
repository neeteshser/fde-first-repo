from openai import OpenAI
client = OpenAI(
    base_url="http://localhost:11434/v1",  # Ollama's OpenAI-compatible endpoint
    api_key="ollama",  # required by the library, ignored by Ollama
)

response = client.chat.completions.create(
    model="llama3.2",
    messages=[
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user", "content": "Explain what a token is in one sentence."},
    ],
    temperature=0.2,
    max_tokens=100,
    stream=True,
    stream_options={"include_usage": True},  # last chunk carries token counts
)
for chunk in response:
    if chunk.choices:
        print(chunk.choices[0].delta.content or "", end="", flush=True)
    if chunk.usage:
        print("\n", chunk.usage)


def ask(prompt, temperature):
    r = client.chat.completions.create(
        model="llama3.2",
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=60,
        stream=True,
    )
    text = ""
    for chunk in r:
        piece = chunk.choices[0].delta.content or "" if chunk.choices else ""
        print(piece, end="", flush=True)
        text += piece
    print()
    return text


for temp in (0, 1.0):
    print(f"--- temperature {temp} ---")
    for _ in range(3):
        ask("Write a one-sentence tagline for a customer-service app.", temp)
