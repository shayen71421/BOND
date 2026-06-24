import pytest

from app.core.config import Settings
from app.models import Confidence, EntityType, Evidence, VerificationStatus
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
            ),
            Evidence(
                source="Reddit",
                source_url=f"https://www.reddit.com/user/{username}",
                discovery_method="public profile URL existence check",
                confidence=Confidence.LOW,
                verification_status=VerificationStatus.UNVERIFIED,
                summary=f"No confirmed public Reddit profile was observed for username '{username}'.",
            ),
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
            ),
            Evidence(
                source="RDAP Domain",
                source_url=f"https://rdap.org/domain/{domain}",
                discovery_method="public RDAP domain lookup",
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Public RDAP metadata was observed for domain '{domain}'.",
                raw={"domain": domain, "registrar": "Example Registrar"},
            ),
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
                source="Reverse DNS",
                discovery_method="public reverse DNS lookup",
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"IP address '{ip}' has public reverse DNS hostname 'dns.example'.",
                raw={"ip": ip, "hostname": "dns.example", "aliases": [], "addresses": [ip]},
            ),
            Evidence(
                source="RDAP IP",
                source_url=f"https://rdap.org/ip/{ip}",
                discovery_method="public RDAP IP lookup",
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Public RDAP metadata was observed for IP address '{ip}'.",
                raw={"ip": ip, "asn": 15133, "name": "EDGECAST"},
            ),
        ]


@pytest.mark.asyncio
async def test_username_investigation_builds_provenance_graph_and_timeline() -> None:
    service = InvestigationService(settings=Settings(groq_api_key=None), collector=FakeCollector())

    result = await service.investigate_username("john_doe")

    assert result.subject == "john_doe"
    assert len(result.evidence) == 2
    assert len(result.entities) == 2
    assert len(result.relationships) == 1
    assert len(result.graph.nodes) == 2
    assert len(result.graph.edges) == 1
    assert result.graph.edges[0].evidence_ids == [result.evidence[0].id]
    assert result.timeline[0].title == "Investigation Started"
    assert result.timeline[1].evidence_ids == [result.evidence[0].id]
    assert result.report.executive_summary == (
        "Username 'john_doe' was checked against 2 public source(s). "
        "1 public signal(s) were observed."
    )


@pytest.mark.asyncio
async def test_domain_investigation_builds_dns_and_rdap_graph() -> None:
    service = InvestigationService(settings=Settings(groq_api_key=None), internet_collector=FakeInternetCollector())

    result = await service.investigate_domain("example.com")

    assert result.subject_type == EntityType.DOMAIN
    assert len(result.evidence) == 2
    assert {entity.type for entity in result.entities} == {
        EntityType.DOMAIN,
        EntityType.IP_ADDRESS,
        EntityType.ORGANIZATION,
    }
    assert {relationship.type for relationship in result.relationships} == {"resolves_to", "registered_to"}
    assert len(result.graph.edges) == 2


@pytest.mark.asyncio
async def test_email_investigation_links_email_to_domain_and_domain_findings() -> None:
    service = InvestigationService(settings=Settings(groq_api_key=None), internet_collector=FakeInternetCollector())

    result = await service.investigate_email("analyst@example.com")

    assert result.subject_type == EntityType.EMAIL
    assert result.entities[0].label == "analyst@example.com"
    assert {relationship.type for relationship in result.relationships} == {
        "uses_domain",
        "resolves_to",
        "registered_to",
    }


@pytest.mark.asyncio
async def test_ip_investigation_builds_reverse_dns_asn_and_org_graph() -> None:
    service = InvestigationService(settings=Settings(groq_api_key=None), internet_collector=FakeInternetCollector())

    result = await service.investigate_ip("8.8.8.8")

    assert result.subject_type == EntityType.IP_ADDRESS
    assert {entity.type for entity in result.entities} == {
        EntityType.IP_ADDRESS,
        EntityType.HOSTNAME,
        EntityType.ASN,
        EntityType.ORGANIZATION,
    }
    assert {relationship.type for relationship in result.relationships} == {
        "observed_in",
        "routed_by",
        "registered_to",
    }
