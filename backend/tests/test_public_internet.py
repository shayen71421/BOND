import socket

import pytest

from app.models import VerificationStatus
from app.services import public_internet
from app.services.public_internet import PublicInternetCollector


@pytest.mark.asyncio
async def test_domain_dns_collector_records_public_addresses(monkeypatch) -> None:
    async def fake_getaddrinfo(domain: str):
        assert domain == "example.com"
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2606:2800:220:1:248:1893:25c8:1946", 0, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
        ]

    monkeypatch.setattr(public_internet, "socket_getaddrinfo", fake_getaddrinfo)
    collector = PublicInternetCollector()

    evidence = await collector._resolve_domain("example.com")

    assert evidence.verification_status == VerificationStatus.OBSERVED
    assert evidence.source == "DNS"
    assert evidence.raw["records"] == [
        {"record_type": "A", "value": "93.184.216.34"},
        {"record_type": "AAAA", "value": "2606:2800:220:1:248:1893:25c8:1946"},
    ]


@pytest.mark.asyncio
async def test_reverse_dns_collector_records_hostname(monkeypatch) -> None:
    async def fake_gethostbyaddr(ip: str):
        assert ip == "8.8.8.8"
        return ("dns.google", [], ["8.8.8.8"])

    monkeypatch.setattr(public_internet, "socket_gethostbyaddr", fake_gethostbyaddr)
    collector = PublicInternetCollector()

    evidence = await collector._reverse_dns("8.8.8.8")

    assert evidence.verification_status == VerificationStatus.OBSERVED
    assert evidence.raw["hostname"] == "dns.google"


@pytest.mark.asyncio
async def test_rdap_collector_records_public_metadata(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200
        url = "https://rdap.example/domain/example.com"
        text = ""

        def json(self):
            return {"handle": "EXAMPLE", "registrar": "Example Registrar"}

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback) -> None:
            return None

        async def get(self, url: str):
            assert url == "https://rdap.example/domain/example.com"
            return FakeResponse()

    monkeypatch.setattr(public_internet.httpx, "AsyncClient", FakeAsyncClient)
    collector = PublicInternetCollector(rdap_base_url="https://rdap.example")

    evidence = await collector._lookup_domain_rdap("example.com")

    assert evidence.verification_status == VerificationStatus.OBSERVED
    assert evidence.raw["domain"] == "example.com"
    assert evidence.raw["registrar"] == "Example Registrar"
