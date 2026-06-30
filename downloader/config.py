from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DownloaderConfig:
    """Runtime settings that affect downloader throughput."""

    global_concurrency: int = 300
    per_domain_concurrency: int = 75
    connect_timeout_seconds: float = 3.0
    read_timeout_seconds: float = 10.0
    total_request_timeout_seconds: float = 15.0
    dns_cache_ttl_seconds: int = 300
    queue_max_size: int = 100_000
    duration_seconds: float = 60.0
    download_chunk_size_bytes: int = 64 * 1024
    output_dir: Path = Path("downloads")
    max_retries: int = 0
    user_agent: str = "HighThroughputHtmlDownloader/0.1"

    @property
    def worker_count(self) -> int:
        return self.global_concurrency
