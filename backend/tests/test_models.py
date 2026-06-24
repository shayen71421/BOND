import pytest
from pydantic import ValidationError

from app.models import (
    DomainInvestigationRequest,
    EmailInvestigationRequest,
    IPInvestigationRequest,
    UsernameInvestigationRequest,
)


def test_username_validation_accepts_common_aliases() -> None:
    payload = UsernameInvestigationRequest(username="john_doe-1.dev")

    assert payload.username == "john_doe-1.dev"


@pytest.mark.parametrize("username", ["bad user", "name@example.com", "../../etc/passwd", ""])
def test_username_validation_rejects_unsafe_input(username: str) -> None:
    with pytest.raises(ValidationError):
        UsernameInvestigationRequest(username=username)


def test_domain_validation_normalizes_domains_and_urls() -> None:
    assert DomainInvestigationRequest(domain="Example.COM.").domain == "example.com"
    assert DomainInvestigationRequest(domain="https://Sub.Example.com/path").domain == "sub.example.com"


@pytest.mark.parametrize("domain", ["localhost", "-example.com", "exa_mple.com", "example..com"])
def test_domain_validation_rejects_invalid_domains(domain: str) -> None:
    with pytest.raises(ValidationError):
        DomainInvestigationRequest(domain=domain)


def test_email_validation_normalizes_and_requires_valid_domain() -> None:
    assert EmailInvestigationRequest(email="Analyst@Example.COM").email == "analyst@example.com"

    with pytest.raises(ValidationError):
        EmailInvestigationRequest(email="analyst@localhost")


def test_ip_validation_accepts_public_ip_and_rejects_private_ip() -> None:
    assert IPInvestigationRequest(ip="8.8.8.8").ip == "8.8.8.8"

    with pytest.raises(ValidationError):
        IPInvestigationRequest(ip="127.0.0.1")
