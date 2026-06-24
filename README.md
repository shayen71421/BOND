# BOND AI

Behavioral OSINT and network discovery platform.

This repository is being built phase by phase. Phase 1 implements a safe, public-source username investigation backend with evidence provenance, timeline generation, relationship graph output, and a Groq-only reasoning layer.

## Phase 1 Scope

- FastAPI backend with versioned REST routes.
- Username investigation workflow for public profile discovery.
- Evidence records with source, method, confidence, timestamp, and verification status.
- Relationship graph and investigation timeline.
- AI reasoning layer using Groq only, configured from environment variables.
- Unit and API tests.

Out of scope for Phase 1:

- Frontend UI.
- PostgreSQL persistence.
- PDF export.
- Automated scraping of private or authenticated systems.
- Intrusion, exploitation, credential collection, or offensive functionality.

## Local Setup

Use a Python virtual environment. Do not install dependencies globally.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cp .env.example .env
pytest backend/tests
uvicorn app.main:app --reload --app-dir backend
```

The API will be available at `http://127.0.0.1:8000`.

## Environment

`GROQ_API_KEY` is optional for local tests. If it is missing, the reasoning engine returns deterministic local reasoning and marks the provider as `local`.

Production AI reasoning must use Groq only.

## API

- `GET /health`
- `POST /api/v1/investigations/username`

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/investigations/username \
  -H 'Content-Type: application/json' \
  -d '{"username":"john_doe"}'
```

## Safety

BOND AI only analyzes publicly available information. The codebase must not include offensive actions, account access, private-system scraping, exploit execution, or credential collection.
