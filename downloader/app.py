from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from .concurrency import ConcurrencyLimiter
from .config import DownloaderConfig
from .download import DownloadResult, download_html_page_with_policy
from .failure import DownloadFailure, RetryPolicy
from .frontier import UrlFrontier
from .reporting import DownloadSummary, summarize_downloads
from .scheduler import RunStats, run_for_duration
from .storage import storage_path_for_url


@dataclass(slots=True)
class DownloaderRunResult:
    downloads: list[DownloadResult] = field(default_factory=list)
    failures: list[DownloadFailure] = field(default_factory=list)
    run_stats: RunStats | None = None
    summary: DownloadSummary | None = None


async def run_downloader(
    seed_urls: Iterable[str],
    config: DownloaderConfig = DownloaderConfig(),
) -> DownloaderRunResult:
    from .http_client import create_http_session

    async with create_http_session(config) as session:
        return await run_downloader_with_session(
            session=session,
            seed_urls=seed_urls,
            config=config,
        )


async def run_downloader_with_session(
    session: Any,
    seed_urls: Iterable[str],
    config: DownloaderConfig,
) -> DownloaderRunResult:
    frontier = UrlFrontier(max_size=config.queue_max_size)
    await frontier.seed(seed_urls)

    limiter = ConcurrencyLimiter(
        global_limit=config.global_concurrency,
        per_domain_limit=config.per_domain_concurrency,
    )
    retry_policy = RetryPolicy(max_retries=config.max_retries)
    result = DownloaderRunResult()

    async def process_url(url: str) -> None:
        destination_path = storage_path_for_url(url, config.output_dir)
        outcome = await download_html_page_with_policy(
            session=session,
            url=url,
            destination_path=destination_path,
            chunk_size_bytes=config.download_chunk_size_bytes,
            retry_policy=retry_policy,
        )

        if isinstance(outcome, DownloadResult):
            result.downloads.append(outcome)
        else:
            result.failures.append(outcome)

    result.run_stats = await run_for_duration(
        duration_seconds=config.duration_seconds,
        worker_count=config.worker_count,
        frontier=frontier,
        limiter=limiter,
        process_url=process_url,
    )
    result.summary = summarize_downloads(
        result.downloads,
        elapsed_seconds=result.run_stats.elapsed_seconds,
    )
    return result
