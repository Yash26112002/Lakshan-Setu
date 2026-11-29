# ── Stage 1: build React web app ──────────────────────────────────────────────
FROM node:22-slim AS web-builder

WORKDIR /build/web

COPY web/package.json web/package-lock.json* ./
RUN npm ci

COPY web/ ./
RUN npm run build


# ── Stage 2: Python runtime serving API + web/dist ────────────────────────────
FROM python:3.12-slim AS runtime

# Install uv for fast dependency installation. A fixed version, not "latest": a build next month must not silently
# run different installer code. Bump it on purpose.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /usr/local/bin/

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

# Run as an ordinary user, not root: if the app is ever broken into, the attacker is not root in the container.
# ./var is where the cached accuracy report (and, with no DATABASE_URL, the SQLite file) lives; that user owns it.
# If you bind-mount ./var from a Linux host, give that folder to uid 10001 (chown -R 10001 var).
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && mkdir -p ./var \
    && chown -R app:app ./var
USER app

EXPOSE 8000

# "Healthy" means the server answers and its database answers.
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import json,sys,urllib.request; sys.exit(0 if json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4))['ok'] else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
