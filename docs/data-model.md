# Data Model

Phase 1 uses Pydantic response models. PostgreSQL persistence will be introduced in a later phase.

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
