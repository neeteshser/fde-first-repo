# ---------- Search Agent API (Day 23 multi-agent workflow + FastAPI) ----------
FROM python:3.12-slim

# no .pyc files; print logs immediately so `docker logs` shows them; no pip cache in the image
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/opt/hf \
    ANONYMIZED_TELEMETRY=False

WORKDIR /app

# 1. dependencies first: Docker caches this layer until requirements.txt changes
RUN pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2. bake the embedding model into the image: no download at startup, works offline
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# 3. the app (.dockerignore keeps out .env, tests, venv and logs)
COPY . .

# 4. don't run as root
RUN useradd --create-home --uid 1000 appuser
USER appuser

# safe defaults: production mode, no Hugging Face calls at runtime. The key is NOT here: pass it at run time.
ENV APP_ENV=prod \
    HF_HUB_OFFLINE=1
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)"

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
