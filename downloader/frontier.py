import asyncio
from collections.abc import Iterable
from urllib.parse import urlsplit

from .html_filter import is_likely_html_url
from .urls import normalize_url


class UrlFrontier:
    """Bounded async queue for URLs waiting to be downloaded."""

    def __init__(
        self,
        max_size: int,
        allowed_domains: Iterable[str] | None = None,
    ) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue(maxsize=max_size)
        self._seen_urls: set[str] = set()
        self._allowed_domains = (
            {domain.lower() for domain in allowed_domains}
            if allowed_domains is not None
            else None
        )

    @property
    def size(self) -> int:
        return self._queue.qsize()

    @property
    def seen_count(self) -> int:
        return len(self._seen_urls)

    async def seed(self, urls: Iterable[str]) -> int:
        accepted_count = 0
        for url in urls:
            if await self.enqueue(url):
                accepted_count += 1
        return accepted_count

    async def enqueue(self, url: str, base_url: str | None = None) -> bool:
        normalized_url = normalize_url(url, base_url)
        if normalized_url is None:
            return False

        if not is_likely_html_url(normalized_url):
            return False

        if not self._is_allowed_domain(normalized_url):
            return False

        if normalized_url in self._seen_urls:
            return False

        self._seen_urls.add(normalized_url)
        await self._queue.put(normalized_url)
        return True

    async def dequeue(self, timeout_seconds: float = 0.25) -> str | None:
        try:
            return await asyncio.wait_for(
                self._queue.get(),
                timeout=timeout_seconds,
            )
        except TimeoutError:
            return None

    def task_done(self) -> None:
        self._queue.task_done()

    def _is_allowed_domain(self, url: str) -> bool:
        if self._allowed_domains is None:
            return True

        hostname = urlsplit(url).hostname
        return hostname is not None and hostname.lower() in self._allowed_domains
