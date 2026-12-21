from dotenv import load_dotenv
from langfuse import get_client

load_dotenv()                 # LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST
langfuse = get_client()

# $ per 1M tokens (input, output). Groq list price; local Ollama is free.
PRICES = {"openai/gpt-oss-20b": (0.075, 0.30), "llama3.2": (0.0, 0.0)}


def cost(model, tokens_in, tokens_out):
    p_in, p_out = PRICES.get(model, (0.0, 0.0))
    return {"input": tokens_in * p_in / 1_000_000, "output": tokens_out * p_out / 1_000_000}