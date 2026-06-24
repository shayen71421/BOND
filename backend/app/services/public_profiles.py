from dataclasses import dataclass

import httpx

from app.models import Confidence, Evidence, VerificationStatus


@dataclass(frozen=True)
class PublicProfileSource:
    name: str
    profile_url_template: str
    method: str

    def url_for(self, username: str) -> str:
        return self.profile_url_template.format(username=username)


PUBLIC_USERNAME_SOURCES: tuple[PublicProfileSource, ...] = (
    PublicProfileSource("GitHub", "https://github.com/{username}", "public profile URL existence check"),
    PublicProfileSource("GitLab", "https://gitlab.com/{username}", "public profile URL existence check"),
    PublicProfileSource("Reddit", "https://www.reddit.com/user/{username}", "public profile URL existence check"),
    PublicProfileSource("Hacker News", "https://news.ycombinator.com/user?id={username}", "public profile URL existence check"),
    PublicProfileSource("Stack Overflow", "https://stackoverflow.com/users/{username}", "public profile URL existence check"),
    PublicProfileSource("Mastodon", "https://mastodon.social/@{username}", "public profile URL existence check"),
)


class PublicProfileCollector:
    def __init__(self, timeout_seconds: float = 8.0) -> None:
        self.timeout_seconds = timeout_seconds

    async def investigate_username(self, username: str) -> list[Evidence]:
        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "BOND-AI/0.1 public-osint-research"},
        ) as client:
            results = []
            for source in PUBLIC_USERNAME_SOURCES:
                results.append(await self._check_source(client, source, username))
            return results

    async def _check_source(
        self,
        client: httpx.AsyncClient,
        source: PublicProfileSource,
        username: str,
    ) -> Evidence:
        url = source.url_for(username)
        try:
            response = await client.get(url)
        except httpx.HTTPError as exc:
            return Evidence(
                source=source.name,
                source_url=url,
                discovery_method=source.method,
                confidence=Confidence.LOW,
                verification_status=VerificationStatus.ERROR,
                summary=f"{source.name} check failed: {exc.__class__.__name__}",
                raw={"error": exc.__class__.__name__},
            )

        if response.status_code == 200:
            return Evidence(
                source=source.name,
                source_url=str(response.url),
                discovery_method=source.method,
                confidence=Confidence.MEDIUM,
                verification_status=VerificationStatus.OBSERVED,
                summary=f"Possible public {source.name} profile observed for username '{username}'.",
                raw={"status_code": response.status_code, "final_url": str(response.url)},
            )

        confidence = Confidence.LOW
        status = VerificationStatus.UNVERIFIED
        return Evidence(
            source=source.name,
            source_url=url,
            discovery_method=source.method,
            confidence=confidence,
            verification_status=status,
            summary=f"No confirmed public {source.name} profile was observed for username '{username}'.",
            raw={"status_code": response.status_code, "final_url": str(response.url)},
        )
