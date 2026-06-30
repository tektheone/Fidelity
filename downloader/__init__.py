"""High-throughput HTML downloader package."""

from .concurrency import ConcurrencyLimiter
from .config import DownloaderConfig
from .download import DownloadResult, download_html_page
from .frontier import UrlFrontier
from .html_filter import is_html_content_type, is_likely_html_url
from .scheduler import RunStats, run_for_duration
from .storage import storage_path_for_url
from .urls import normalize_url
from .worker import WorkerStats, create_worker_tasks, run_worker

__all__ = [
    "ConcurrencyLimiter",
    "DownloadResult",
    "DownloaderConfig",
    "RunStats",
    "UrlFrontier",
    "WorkerStats",
    "create_worker_tasks",
    "download_html_page",
    "is_html_content_type",
    "is_likely_html_url",
    "normalize_url",
    "run_for_duration",
    "run_worker",
    "storage_path_for_url",
]
