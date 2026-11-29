# ── Stage 1: build React web app ──────────────────────────────────────────────
FROM node:22-slim AS web-builder

WORKDIR /build/web

COPY web/package.json web/package-lock.json* ./
RUN npm ci

COPY web/ ./
RUN npm run build


# ── Stage 2: Python runtime serving API + web/dist ────────────────────────────
FROM python:3.12-slim AS runtime

# Install uv for fast dependency installation
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Install Python dependencies (cached layer before copying app/)
COPY server/pyproject.toml ./
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy server source
COPY server/app ./app
COPY server/scripts ./scripts
COPY data ./data

# Copy React build from Stage 1
COPY --from=web-builder /build/web/dist ./web/dist

# Mount point for ./var (the cached accuracy report; the database is in the PostgreSQL service)
RUN mkdir -p ./var

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
