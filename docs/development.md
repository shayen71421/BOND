# Development Guide

## Python Environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
```

Do not install project dependencies globally.

## Tests

```bash
pytest backend/tests --cov=backend/app --cov-report=term-missing
```

## Run API

```bash
docker compose up -d postgres
alembic upgrade head
uvicorn app.main:app --reload --app-dir backend
```

## Configuration

Use environment variables or `.env`.

Required for Groq reasoning:

```bash
GROQ_API_KEY=...
GROQ_MODEL=llama-3.3-70b-versatile
```

No API keys should be committed.

## Migrations

```bash
alembic upgrade head
alembic downgrade -1
```
