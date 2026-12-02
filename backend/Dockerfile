FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create dedicated unprivileged runtime user
RUN groupadd --gid 10001 ainguard && \
    useradd --uid 10001 --gid ainguard --shell /usr/sbin/nologin --no-create-home ainguard

COPY pyproject.toml ./
COPY app ./app
COPY alembic.ini ./

RUN pip install --upgrade pip && \
    pip install . && \
    chown -R ainguard:ainguard /app

USER ainguard

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
