FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-cache embedding model during build (40s during build, not runtime)
# This prevents timeout during Railway health check at startup
RUN python -c "import os; os.environ['CHROMA_TELEMETRY_IMPL'] = 'posthog'; from chromadb.utils import embedding_functions; _ = embedding_functions.DefaultEmbeddingFunction(); print('Embedding model cached')"

COPY . .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=5)"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
