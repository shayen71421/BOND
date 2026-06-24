# Architecture

## Phase 3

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
        +-- PublicInternetCollector
        |     +-- public DNS address lookups
        |     +-- public reverse DNS lookups
        |     +-- public RDAP domain and IP metadata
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
Username, domain, email, or IP input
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
