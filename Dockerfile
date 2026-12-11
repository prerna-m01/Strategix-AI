# Strategix AI: the API and the built dashboard in one image.
#
#   docker build -t strategix-ai .
#   docker compose up            # with PostgreSQL, see docker-compose.yml

# --- 1. Build the dashboard ------------------------------------------------------
FROM node:22-slim AS dashboard
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- 2. Python app ---------------------------------------------------------------
FROM python:3.11-slim AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.11.21 /uv /bin/uv
WORKDIR /app

# Dependencies first, so code changes don't reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY backend ./backend
COPY datasets ./datasets
COPY docs ./docs
COPY scripts/start.sh ./scripts/start.sh
RUN uv sync --frozen --no-dev

# Bake the embedding model into the image so semantic search never
# downloads it at runtime.
ENV EMBEDDING_CACHE_DIR=/app/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/app/models')"

COPY --from=dashboard /frontend/dist ./frontend/dist
ENV FRONTEND_DIST=/app/frontend/dist \
    PORT=8000

# Run as an unprivileged user; logs/ must be writable.
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/logs \
    && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/api/v1/health/live', timeout=4)"
CMD ["sh", "scripts/start.sh"]
