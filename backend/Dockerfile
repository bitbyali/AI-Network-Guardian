FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONOPTIMIZE=1 \
    MALLOC_ARENA_MAX=2 \
    MALLOC_TRIM_THRESHOLD_=65536 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore \
    PIP_DEFAULT_TIMEOUT=60 \
    PYTHONPATH=/app:/app/backend \
    ML_ARTIFACTS_DIR=/app/ml/artifacts

WORKDIR /app/backend

# Create dedicated unprivileged runtime user
RUN groupadd --gid 10001 ainguard && \
    useradd --uid 10001 --gid ainguard --shell /usr/sbin/nologin --no-create-home ainguard

# Cache third-party Python dependencies separately from application source changes
COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN mkdir -p /app/backend/app /app/ml/artifacts && \
    touch /app/backend/app/__init__.py && \
    pip install --retries 5 "setuptools>=69.0" wheel && \
    pip install --no-build-isolation --retries 5 /app/backend

COPY backend/app /app/backend/app
COPY backend/alembic.ini /app/backend/alembic.ini
COPY ml /app/ml

RUN pip install --no-build-isolation --no-deps /app/backend && \
    chown -R ainguard:ainguard /app

USER ainguard

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--timeout-keep-alive", "15"]
