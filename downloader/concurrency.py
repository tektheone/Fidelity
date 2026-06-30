import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlsplit


class ConcurrencyLimiter:
    """Coordinates global and per-domain download concurrency."""

    def __init__(self, global_limit: int, per_domain_limit: int) -> None:
        if global_limit < 1:
            raise ValueError("global_limit must be at least 1")
        if per_domain_limit < 1:
            raise ValueError("per_domain_limit must be at least 1")

        self._global_semaphore = asyncio.Semaphore(global_limit)
        self._domain_semaphores: defaultdict[str, asyncio.Semaphore] = defaultdict(
            lambda: asyncio.Semaphore(per_domain_limit)
        )

    @asynccontextmanager
    async def acquire(self, url: str) -> AsyncIterator[None]:
        domain = _domain_from_url(url)

        async with self._global_semaphore:
            async with self._domain_semaphores[domain]:
                yield


def _domain_from_url(url: str) -> str:
    hostname = urlsplit(url).hostname
    if not hostname:
        raise ValueError(f"URL has no hostname: {url}")
    return hostname.lower()
