# Data Model

Phase 2 persists investigations with SQLAlchemy models and Alembic migrations. Pydantic models remain the API contract.

## Entities

- `Username`
- `Social Profile`
- `Evidence`
- `Investigation`

Planned:

- `User`
- `Email`
- `Domain`
- `Organization`
- `Repository`
- `IP Address`

## Relationships

Implemented:

- `linked_to`
- `observed_in`

Planned:

- `owns`
- `uses`
- `mentions`
- `contributes_to`
- `associated_with`
- `registered_by`

Every relationship stores:

- `source`
- `timestamp`
- `confidence`
- `evidence_ids`

## Evidence

Every evidence record stores:

- `source`
- `source_url`
- `discovery_method`
- `confidence`
- `timestamp`
- `verification_status`
- `summary`
- `raw`

## Tables

- `investigations`
- `evidence`
- `entities`
- `relationships`
- `timeline_events`

The `investigations.result` JSON column stores the complete API response for stable report retrieval. Normalized child tables support later filtering, graph queries, and evidence search.
