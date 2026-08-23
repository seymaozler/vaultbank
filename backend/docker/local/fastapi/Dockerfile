# ============================================================
# STAGE 1: builder — only used to compile packages into wheels
# ============================================================
FROM python:3.13-slim AS builder

# System packages needed at build time (for asyncpg, psycopg, pillow, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY ./backend/requirements.txt .

# Download pip packages and compile them into wheel format into /wheels
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


# ============================================================
# STAGE 2: final — the actual runtime image, clean and small
# ============================================================
FROM python:3.13-slim AS final

# Only system package needed at runtime: the Postgres client library
# (build-essential is NOT here — it was only needed in the builder stage)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user
RUN groupadd -r fastapi && useradd -r -g fastapi fastapi

WORKDIR /app

# Copy the wheels compiled in the builder stage, install them, then discard them
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels

COPY ./backend /app/backend
COPY ./alembic.ini /app/alembic.ini
COPY ./migrations /app/migrations
COPY ./backend/docker/local/fastapi/entrypoint.sh /entrypoint.sh
COPY ./backend/docker/local/fastapi/start.sh /start.sh
RUN chmod +x /entrypoint.sh /start.sh

# Hand ownership over to the fastapi user
RUN chown -R fastapi:fastapi /app

USER fastapi

ENTRYPOINT ["/entrypoint.sh"]
