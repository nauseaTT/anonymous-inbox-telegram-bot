# Author: nauseatt
# ---------------------------------------------------------------------------
# Anonymous Inbox Bot — production container image
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS base

# Fail fast, no .pyc, unbuffered logs (great for `docker logs`)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first for better layer caching
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Run as an unprivileged user and keep the SQLite DB on a writable volume
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /app /data
USER appuser

# Persist the database outside the image layer
VOLUME ["/data"]
ENV DATABASE_URL=sqlite+aiosqlite:////data/anon_inbox.db

# Basic liveness check: the Python process must be importable & alive
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import bot; print(bot.__version__)" || exit 1

CMD ["python", "main.py"]
