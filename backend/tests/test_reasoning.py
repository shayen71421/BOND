import pytest

from app.core.config import Settings
from app.models import Confidence, Evidence, VerificationStatus
from app.services.reasoning import ReasoningEngine


@pytest.mark.asyncio
async def test_local_reasoning_never_requires_groq_key() -> None:
    engine = ReasoningEngine(Settings(groq_api_key=None))
    evidence = [
        Evidence(
            source="GitHub",
            source_url="https://github.com/john_doe",
            discovery_method="public profile URL existence check",
            confidence=Confidence.MEDIUM,
            verification_status=VerificationStatus.OBSERVED,
            summary="Possible public GitHub profile observed for username 'john_doe'.",
        )
    ]

    result = await engine.analyze(evidence)

    assert result.provider == "local"
    assert result.observations == ["Possible public GitHub profile observed for username 'john_doe'."]
    assert result.suggested_next_actions
    assert "intrusion" not in " ".join(result.suggested_next_actions).lower()
