"""High-throughput HTML downloader package."""

from .app import DownloaderRunResult, run_downloader, run_downloader_with_session
from .concurrency import ConcurrencyLimiter
from .config import DownloaderConfig
from .download import (
    DownloadResult,
    download_html_page,
    download_html_page_with_policy,
)
from .failure import DownloadFailure, RetryPolicy
from .frontier import UrlFrontier
from .html_filter import is_html_content_type, is_likely_html_url
from .links import extract_anchor_links
from .reporting import (
    DownloadSummary,
    format_download_result,
    format_download_summary,
    summarize_downloads,
)
from .scheduler import RunStats, run_for_duration
from .storage import storage_path_for_url
from .urls import normalize_url
from .worker import WorkerStats, create_worker_tasks, run_worker

__all__ = [
    "ConcurrencyLimiter",
    "DownloadFailure",
    "DownloadResult",
    "DownloadSummary",
    "DownloaderRunResult",
    "DownloaderConfig",
    "RetryPolicy",
    "RunStats",
    "UrlFrontier",
    "WorkerStats",
    "create_worker_tasks",
    "download_html_page",
    "download_html_page_with_policy",
    "extract_anchor_links",
    "format_download_result",
    "format_download_summary",
    "is_html_content_type",
    "is_likely_html_url",
    "normalize_url",
    "run_downloader",
    "run_downloader_with_session",
    "run_for_duration",
    "run_worker",
    "storage_path_for_url",
    "summarize_downloads",
]
