import pytest
from pydantic import ValidationError

from app.models import UsernameInvestigationRequest


def test_username_validation_accepts_common_aliases() -> None:
    payload = UsernameInvestigationRequest(username="john_doe-1.dev")

    assert payload.username == "john_doe-1.dev"


@pytest.mark.parametrize("username", ["bad user", "name@example.com", "../../etc/passwd", ""])
def test_username_validation_rejects_unsafe_input(username: str) -> None:
    with pytest.raises(ValidationError):
        UsernameInvestigationRequest(username=username)
