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


class FakeInternetCollector:
    async def investigate_domain(self, domain: str) -> list[Evidence]:
        return [
            Evidence(
                source="DNS",
                discovery_method="public DNS address lookup",
                confidence=Confidence.HIGH,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Domain '{domain}' resolved to 1 public address record(s).",
                raw={"domain": domain, "records": [{"record_type": "A", "value": "93.184.216.34"}]},
            )
        ]

    async def investigate_email(self, email: str) -> list[Evidence]:
        domain = email.rsplit("@", 1)[1]
        domain_evidence = await self.investigate_domain(domain)
        return [
            Evidence(
                source="Email Address",
                discovery_method="email domain extraction",
                confidence=Confidence.HIGH,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Email address '{email}' uses domain '{domain}'.",
                raw={"email": email, "domain": domain},
            ),
            *domain_evidence,
        ]

    async def investigate_ip(self, ip: str) -> list[Evidence]:
        return [
            Evidence(
                source="RDAP IP",
                source_url=f"https://rdap.org/ip/{ip}",
                discovery_method="public RDAP IP lookup",
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Public RDAP metadata was observed for IP address '{ip}'.",
                raw={"ip": ip, "asn": 15133, "name": "EDGECAST"},
            )
        ]


async def override_service() -> InvestigationService:
    return InvestigationService(
        settings=Settings(groq_api_key=None),
        collector=FakeCollector(),
        internet_collector=FakeInternetCollector(),
    )


class FakeReadService:
    def __init__(self) -> None:
        self.result: InvestigationResult | None = None

    async def investigate_username(self, username: str) -> InvestigationResult:
        service = InvestigationService(settings=Settings(groq_api_key=None), collector=FakeCollector())
        self.result = await service.investigate_username(username)
        return self.result

    async def investigate_domain(self, domain: str) -> InvestigationResult:
        service = InvestigationService(
            settings=Settings(groq_api_key=None),
            internet_collector=FakeInternetCollector(),
        )
        self.result = await service.investigate_domain(domain)
        return self.result

    async def investigate_email(self, email: str) -> InvestigationResult:
        service = InvestigationService(
            settings=Settings(groq_api_key=None),
            internet_collector=FakeInternetCollector(),
        )
        self.result = await service.investigate_email(email)
        return self.result

    async def investigate_ip(self, ip: str) -> InvestigationResult:
        service = InvestigationService(
            settings=Settings(groq_api_key=None),
            internet_collector=FakeInternetCollector(),
        )
        self.result = await service.investigate_ip(ip)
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
async def test_phase_3_investigation_endpoints_return_structured_results() -> None:
    app.dependency_overrides[get_investigation_service] = override_service
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        domain = await client.post("/api/v1/investigations/domain", json={"domain": "example.com"})
        email = await client.post("/api/v1/investigations/email", json={"email": "analyst@example.com"})
        ip = await client.post("/api/v1/investigations/ip", json={"ip": "8.8.8.8"})
    app.dependency_overrides.clear()

    assert domain.status_code == 200
    assert domain.json()["subject_type"] == "Domain"
    assert domain.json()["graph"]["edges"][0]["label"] == "resolves_to"
    assert email.status_code == 200
    assert email.json()["subject_type"] == "Email"
    assert email.json()["graph"]["edges"][0]["label"] == "uses_domain"
    assert ip.status_code == 200
    assert ip.json()["subject_type"] == "IP Address"
    assert ip.json()["graph"]["edges"][0]["label"] == "routed_by"


@pytest.mark.asyncio
async def test_phase_3_endpoints_reject_invalid_inputs() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        domain = await client.post("/api/v1/investigations/domain", json={"domain": "localhost"})
        email = await client.post("/api/v1/investigations/email", json={"email": "bad email"})
        ip = await client.post("/api/v1/investigations/ip", json={"ip": "127.0.0.1"})

    assert domain.status_code == 422
    assert email.status_code == 422
    assert ip.status_code == 422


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
