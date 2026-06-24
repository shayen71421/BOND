import pytest

from app.core.config import Settings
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
        "Username 'john_doe' was checked against 2 public sources. "
        "1 possible public profile(s) were observed."
    )
