FROM python:3.12-slim

# uv per package management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# curl per healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dipendenze prima (layer caching — questo layer viene rebuilddato solo se cambi dipendenze)
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev

# Codice applicativo
COPY agent/ agent/
COPY interfaces/ interfaces/
COPY memory/schema.sql memory/__init__.py memory/user_store.py memory/
COPY shared/ shared/
COPY skills/ skills/
COPY tools/ tools/
COPY main.py .

# Directory dati (il volume viene montato qui)
RUN mkdir -p /data/backups /data/logs

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

CMD ["uv", "run", "python", "-m", "interfaces.telegram.bot"]
