# Roadmap

BOND AI is built phase by phase. Each phase should be functional, tested, and committed before the next phase starts.

## Completed

### Phase 1: Username Investigation API

- FastAPI backend with versioned routes.
- Public username profile checks.
- Evidence provenance, confidence, and verification status.
- Timeline, graph, reasoning, and report response.
- Groq-only reasoning layer with environment-based configuration.
- Unit and API tests.

### Phase 2: Persistence

- PostgreSQL schema with SQLAlchemy models.
- Alembic migration support.
- Persisted investigations, evidence, entities, relationships, and timeline events.
- Saved investigation list and detail endpoints.
- Repository tests and API tests.

## Remaining Phases

### Phase 3: Domain, Email, and IP Intelligence

- Add domain investigation endpoint.
- Add email investigation endpoint.
- Add IP investigation endpoint.
- Collect only public DNS, WHOIS/RDAP, ASN, provider, and public reference metadata.
- Store all new findings with provenance.
- Extend entity and relationship types where needed.
- Add collector-level unit tests and API tests.

Exit criteria:

- `POST /api/v1/investigations/domain`
- `POST /api/v1/investigations/email`
- `POST /api/v1/investigations/ip`
- All outputs include evidence, relationships, timeline, graph, reasoning, and report sections.

### Phase 4: Correlation Engine

- Correlate usernames, emails, domains, IP addresses, organizations, repositories, and profiles across investigations.
- Add confidence scoring for cross-investigation links.
- Prevent unsupported identity merges.
- Track every correlation back to evidence IDs.
- Add graph expansion support for persisted investigations.

Exit criteria:

- Analysts can retrieve related entities for a saved investigation.
- Relationships include source, timestamp, confidence, and evidence provenance.
- Tests cover false-positive prevention and provenance retention.

### Phase 5: Frontend Analyst Workspace

- Create a Next.js 15 TypeScript frontend.
- Add Tailwind CSS and shadcn/ui.
- Build an investigation search and launch workflow.
- Build React Flow graph view with expandable nodes.
- Add evidence drawer, timeline view, reasoning panel, and report preview.
- Keep the UI dense, operational, and analyst-focused.

Exit criteria:

- Analysts can run an investigation and inspect graph, timeline, evidence, and reasoning in the browser.
- Frontend talks to the existing versioned API.
- Core views work on desktop and mobile.

### Phase 6: Report Generation

- Generate intelligence reports from persisted investigations.
- Add PDF export.
- Include executive summary, entities, evidence, relationship analysis, timeline, next steps, and confidence assessment.
- Ensure reports never include unsupported claims.

Exit criteria:

- `GET /api/v1/investigations/{id}/report`
- PDF export works from the API and frontend.
- Report tests verify provenance and section completeness.

### Phase 7: Caching, Audit Logging, and Operational Hardening

- Add optional Redis cache.
- Add audit logging for investigation requests and report exports.
- Add structured error responses.
- Improve rate limiting for production deployment.
- Add pagination consistently across list endpoints.
- Add Docker Compose services for backend, frontend, PostgreSQL, and Redis.

Exit criteria:

- Local Docker Compose can run the whole stack.
- Audit logs capture who/what/when without storing secrets.
- Tests cover cache behavior and error responses.

### Phase 8: Advanced AI Reasoning

- Expand the Groq reasoning layer into observations, hypotheses, risk indicators, and next-action planning across multiple investigation types.
- Add prompt and response validation.
- Add guardrails that reject invented evidence and offensive recommendations.
- Add deterministic tests with mocked Groq responses.

Exit criteria:

- AI output references only retrieved evidence.
- Unsafe recommended actions are filtered or rejected.
- Tests cover hallucination prevention and malformed model output.

### Phase 9: Documentation and Release Readiness

- Complete architecture diagram.
- Complete database diagram.
- Complete setup guide.
- Complete deployment guide.
- Complete API documentation.
- Complete developer documentation.
- Add coverage reporting and release checklist.

Exit criteria:

- New developers can run the stack from a clean checkout.
- API docs match implementation.
- Test coverage remains at or above 80%.
