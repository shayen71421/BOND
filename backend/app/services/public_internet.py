import asyncio
import socket
from dataclasses import asdict, dataclass
from typing import Any

import httpx

from app.models import Confidence, Evidence, VerificationStatus


USER_AGENT = "BOND-AI/0.1 public-osint-research"
RDAP_BASE_URL = "https://rdap.org"


@dataclass(frozen=True)
class DNSAddress:
    record_type: str
    value: str


class PublicInternetCollector:
    def __init__(self, timeout_seconds: float = 8.0, rdap_base_url: str = RDAP_BASE_URL) -> None:
        self.timeout_seconds = timeout_seconds
        self.rdap_base_url = rdap_base_url.rstrip("/")

    async def investigate_domain(self, domain: str) -> list[Evidence]:
        return [
            await self._resolve_domain(domain),
            await self._lookup_domain_rdap(domain),
        ]

    async def investigate_email(self, email: str) -> list[Evidence]:
        domain = email.rsplit("@", 1)[1]
        evidence = [
            Evidence(
                source="Email Address",
                discovery_method="email domain extraction",
                confidence=Confidence.HIGH,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Email address '{email}' uses domain '{domain}'.",
                raw={"email": email, "domain": domain},
            )
        ]
        evidence.extend(await self.investigate_domain(domain))
        return evidence

    async def investigate_ip(self, ip: str) -> list[Evidence]:
        return [
            await self._reverse_dns(ip),
            await self._lookup_ip_rdap(ip),
        ]

    async def _resolve_domain(self, domain: str) -> Evidence:
        try:
            addresses = await self._get_addresses(domain)
        except OSError as exc:
            return Evidence(
                source="DNS",
                discovery_method="public DNS address lookup",
                confidence=Confidence.LOW,
                verification_status=VerificationStatus.ERROR,
                summary=f"DNS address lookup failed for domain '{domain}': {exc.__class__.__name__}",
                raw={"domain": domain, "error": exc.__class__.__name__},
            )

        if addresses:
            records = [asdict(address) for address in addresses]
            return Evidence(
                source="DNS",
                discovery_method="public DNS address lookup",
                confidence=Confidence.HIGH,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Domain '{domain}' resolved to {len(records)} public address record(s).",
                raw={"domain": domain, "records": records},
            )

        return Evidence(
            source="DNS",
            discovery_method="public DNS address lookup",
            confidence=Confidence.LOW,
            verification_status=VerificationStatus.UNVERIFIED,
            summary=f"No public address records were observed for domain '{domain}'.",
            raw={"domain": domain, "records": []},
        )

    async def _reverse_dns(self, ip: str) -> Evidence:
        try:
            hostname, aliases, addresses = await socket_gethostbyaddr(ip)
        except OSError as exc:
            return Evidence(
                source="Reverse DNS",
                discovery_method="public reverse DNS lookup",
                confidence=Confidence.LOW,
                verification_status=VerificationStatus.UNVERIFIED,
                summary=f"No public reverse DNS hostname was observed for IP address '{ip}'.",
                raw={"ip": ip, "error": exc.__class__.__name__},
            )

        return Evidence(
            source="Reverse DNS",
            discovery_method="public reverse DNS lookup",
            confidence=Confidence.MEDIUM,
            verification_status=VerificationStatus.OBSERVED,
            summary=f"IP address '{ip}' has public reverse DNS hostname '{hostname}'.",
            raw={"ip": ip, "hostname": hostname, "aliases": aliases, "addresses": addresses},
        )

    async def _lookup_domain_rdap(self, domain: str) -> Evidence:
        return await self._lookup_rdap(
            url=f"{self.rdap_base_url}/domain/{domain}",
            subject=domain,
            subject_key="domain",
            source="RDAP Domain",
            method="public RDAP domain lookup",
            observed_summary=f"Public RDAP metadata was observed for domain '{domain}'.",
            missing_summary=f"No public RDAP domain metadata was observed for domain '{domain}'.",
        )

    async def _lookup_ip_rdap(self, ip: str) -> Evidence:
        return await self._lookup_rdap(
            url=f"{self.rdap_base_url}/ip/{ip}",
            subject=ip,
            subject_key="ip",
            source="RDAP IP",
            method="public RDAP IP lookup",
            observed_summary=f"Public RDAP metadata was observed for IP address '{ip}'.",
            missing_summary=f"No public RDAP IP metadata was observed for IP address '{ip}'.",
        )

    async def _lookup_rdap(
        self,
        url: str,
        subject: str,
        subject_key: str,
        source: str,
        method: str,
        observed_summary: str,
        missing_summary: str,
    ) -> Evidence:
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                response = await client.get(url)
        except httpx.HTTPError as exc:
            return Evidence(
                source=source,
                source_url=url,
                discovery_method=method,
                confidence=Confidence.LOW,
                verification_status=VerificationStatus.ERROR,
                summary=f"{source} failed for '{subject}': {exc.__class__.__name__}",
                raw={subject_key: subject, "error": exc.__class__.__name__},
            )

        raw: dict[str, Any]
        try:
            raw = response.json()
        except ValueError:
            raw = {"body": response.text[:500]}
        raw[subject_key] = subject
        raw["status_code"] = response.status_code

        if response.status_code == 200:
            return Evidence(
                source=source,
                source_url=str(response.url),
                discovery_method=method,
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=observed_summary,
                raw=raw,
            )

        return Evidence(
            source=source,
            source_url=url,
            discovery_method=method,
            confidence=Confidence.LOW,
            verification_status=VerificationStatus.UNVERIFIED,
            summary=missing_summary,
            raw=raw,
        )

    async def _get_addresses(self, domain: str) -> list[DNSAddress]:
        infos = await socket_getaddrinfo(domain)
        addresses: dict[tuple[str, str], DNSAddress] = {}
        for family, _, _, _, sockaddr in infos:
            value = sockaddr[0]
            record_type = "AAAA" if family == socket.AF_INET6 else "A"
            addresses[(record_type, value)] = DNSAddress(record_type=record_type, value=value)
        return sorted(addresses.values(), key=lambda address: (address.record_type, address.value))


async def socket_getaddrinfo(domain: str) -> list[tuple[Any, ...]]:
    return await asyncio.to_thread(socket.getaddrinfo, domain, None, socket.AF_UNSPEC, socket.SOCK_STREAM)


async def socket_gethostbyaddr(ip: str) -> tuple[str, list[str], list[str]]:
    return await asyncio.to_thread(socket.gethostbyaddr, ip)
