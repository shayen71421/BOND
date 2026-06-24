# Architecture

## Phase 2

```text
Client
  |
  v
FastAPI /api/v1
  |
  +-- Input validation
  +-- In-process rate limit
  +-- InvestigationService
        |
        +-- PublicProfileCollector
        |     +-- public profile URL checks only
        |
        +-- ReasoningEngine
        |     +-- Groq API when GROQ_API_KEY is present
        |     +-- deterministic local fallback for development/tests
        |
        +-- InvestigationRepository
              +-- PostgreSQL via SQLAlchemy
              +-- Alembic-managed schema
```

## Data Flow

```text
Subject input
  -> validated request
  -> public-source collection
  -> evidence records
  -> entities and relationships
  -> timeline
  -> graph
  -> reasoning
  -> persisted investigation
  -> report response
```

## Safety Boundary

Collectors may only query public, unauthenticated resources. They must not perform account access, credential collection, exploitation, intrusion, bypasses, or private-system scraping.

## Future Phases

1. Domain, email, and IP collectors.
2. Next.js analyst workspace with React Flow graph view.
3. PDF report export.
4. Redis-backed caching and distributed rate limiting.
