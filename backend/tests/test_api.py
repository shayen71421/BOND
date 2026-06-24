import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.investigations import get_investigation_service
from app.core.config import Settings
from app.main import app
from app.models import Confidence, Evidence, VerificationStatus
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
