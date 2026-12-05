FROM node:24-bookworm-slim AS frontend-build

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

ENV VITE_API_URL=/gateway

RUN npm run build


FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PIP_NO_CACHE_DIR=1 \
    VERIVOX_DATABASE_PATH=/app/storage/verivox.db

WORKDIR /app

COPY requirements.lock.txt ./

RUN pip install --no-cache-dir -r requirements.lock.txt \
    && pip check

COPY src/ ./src/
COPY policies/ ./policies/
COPY data/ ./data/
COPY benchmarks/ ./benchmarks/
COPY tests/ ./tests/
COPY pyproject.toml ./

COPY --from=frontend-build /build/frontend/dist ./frontend/dist

RUN groupadd --system verivox \
    && useradd --system --gid verivox verivox \
    && mkdir -p /app/storage \
    && chown -R verivox:verivox /app

USER verivox

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/gateway/api/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "verivox.container_app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]