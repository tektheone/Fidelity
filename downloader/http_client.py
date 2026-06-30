from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aiohttp

from .config import DownloaderConfig


@asynccontextmanager
async def create_http_session(
    config: DownloaderConfig,
) -> AsyncIterator[aiohttp.ClientSession]:
    timeout = aiohttp.ClientTimeout(
        total=config.total_request_timeout_seconds,
        connect=config.connect_timeout_seconds,
        sock_read=config.read_timeout_seconds,
    )
    connector = aiohttp.TCPConnector(
        limit=config.global_concurrency,
        limit_per_host=config.per_domain_concurrency,
        ttl_dns_cache=config.dns_cache_ttl_seconds,
        keepalive_timeout=30,
        enable_cleanup_closed=True,
    )
    headers = {
        "User-Agent": config.user_agent,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
    }

    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        headers=headers,
        raise_for_status=False,
    ) as session:
        yield session
