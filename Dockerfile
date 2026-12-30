# syntax=docker/dockerfile:1
# Image for the RAG API. Python 3.12 matches CI and the local test environment.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ANONYMIZED_TELEMETRY=False \
    RAG_STORE_DIR=/data/store \
    RAG_DOCS_DIR=/data/docs

WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY rag_lab ./rag_lab

# Run as an unprivileged user. The store and documents live in /data.
RUN useradd --create-home --uid 10001 app \
 && mkdir -p /data/store /data/docs \
 && chown -R app:app /data
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "rag_lab.api:create_app_from_env", "--factory", "--host", "0.0.0.0", "--port", "8000"]
