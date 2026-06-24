from collections import defaultdict, deque
from time import monotonic

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


settings = get_settings()
_requests_by_client: dict[str, deque[float]] = defaultdict(deque)


async def rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    now = monotonic()
    window_seconds = 60
    client_requests = _requests_by_client[client]

    while client_requests and now - client_requests[0] > window_seconds:
        client_requests.popleft()

    if len(client_requests) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="rate limit exceeded",
        )

    client_requests.append(now)
