FROM node:24-bookworm-slim AS frontend
WORKDIR /web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV FASTEMBED_CACHE_PATH=/app/models
COPY server/requirements.txt server/
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r server/requirements.txt
COPY server/ server/
RUN --mount=type=bind,source=kb/facts.md,target=/app/kb/facts.md python -m server.draft kb/confirmed.txt
RUN python -c "from fastembed import TextEmbedding; from server.embeddings import MODEL; TextEmbedding(model_name=MODEL, lazy_load=True)" && chown -R 10001:0 /app/models
COPY --from=frontend /web/dist web/dist
ENV HF_HUB_OFFLINE=1
USER 10001
CMD ["sh", "-c", "exec uvicorn server.app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-access-log"]
