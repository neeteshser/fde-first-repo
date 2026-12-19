import os
from dotenv import load_dotenv

load_dotenv()

# CrewAI sends anonymous usage data by default; turn it off
os.environ.setdefault("CREWAI_TELEMETRY_OPT_OUT", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

USE_OLLAMA = True          # True = local llama3.2 (no limits), False = Groq (better quality)
OLLAMA_MODEL = "llama3.2"
GROQ_MODEL = "openai/gpt-oss-20b"