import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.investigations import get_investigation_service
from app.core.config import Settings
from app.main import app
from app.models import Confidence, Evidence, InvestigationResult, InvestigationSummary, VerificationStatus
from app.services.investigations import InvestigationService


class FakeCollector:
    async def investigate_username(self, username: str) -> list[Evidence]:
        return [
            Evidence(
                source="GitHub",
                source_url=f"https://github.com/{username}",
                discovery_method="public profile URL existence check",
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Possible public GitHub profile observed for username '{username}'.",
            )
        ]


async def override_service() -> InvestigationService:
    return InvestigationService(settings=Settings(groq_api_key=None), collector=FakeCollector())


class FakeReadService:
    def __init__(self) -> None:
        self.result: InvestigationResult | None = None

    async def investigate_username(self, username: str) -> InvestigationResult:
        service = InvestigationService(settings=Settings(groq_api_key=None), collector=FakeCollector())
        self.result = await service.investigate_username(username)
        return self.result

    def list_investigations(self, limit: int, offset: int) -> list[InvestigationSummary]:
        if self.result is None:
            return []
        return [
            InvestigationSummary(
                id=self.result.id,
                subject=self.result.subject,
                subject_type=self.result.subject_type,
                started_at=self.result.started_at,
                completed_at=self.result.completed_at,
                evidence_count=len(self.result.evidence),
            )
        ]

    def get_investigation(self, investigation_id):
        if self.result is not None and self.result.id == investigation_id:
            return self.result
        return None


@pytest.mark.asyncio
async def test_health() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_username_api_returns_structured_investigation() -> None:
    app.dependency_overrides[get_investigation_service] = override_service
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/investigations/username", json={"username": "john_doe"})
    app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()
    assert body["subject"] == "john_doe"
    assert body["reasoning"]["provider"] == "local"
    assert body["evidence"][0]["source"] == "GitHub"
    assert body["graph"]["edges"][0]["label"] == "linked_to"


@pytest.mark.asyncio
async def test_username_api_rejects_invalid_username() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/investigations/username", json={"username": "bad user"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_investigation_read_endpoints() -> None:
    fake_service = FakeReadService()

    async def override_read_service() -> FakeReadService:
        return fake_service

    app.dependency_overrides[get_investigation_service] = override_read_service
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post("/api/v1/investigations/username", json={"username": "john_doe"})
        investigation_id = created.json()["id"]
        listed = await client.get("/api/v1/investigations")
        loaded = await client.get(f"/api/v1/investigations/{investigation_id}")
        missing = await client.get("/api/v1/investigations/00000000-0000-0000-0000-000000000000")
    app.dependency_overrides.clear()

    assert listed.status_code == 200
    assert listed.json()[0]["id"] == investigation_id
    assert loaded.status_code == 200
    assert loaded.json()["id"] == investigation_id
    assert missing.status_code == 404
