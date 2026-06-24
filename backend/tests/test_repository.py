import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.db.models import Base
from app.db.repository import InvestigationRepository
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


def make_repository() -> InvestigationRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return InvestigationRepository(session_factory())


@pytest.mark.asyncio
async def test_repository_persists_and_loads_investigation() -> None:
    repository = make_repository()
    service = InvestigationService(
        settings=Settings(groq_api_key=None),
        collector=FakeCollector(),
        repository=repository,
    )

    created = await service.investigate_username("john_doe")
    loaded = service.get_investigation(created.id)
    summaries = service.list_investigations(limit=10, offset=0)

    assert loaded is not None
    assert loaded.id == created.id
    assert loaded.evidence[0].source == "GitHub"
    assert summaries[0].id == created.id
    assert summaries[0].evidence_count == 1
