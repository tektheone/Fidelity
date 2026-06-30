"""High-throughput HTML downloader package."""

from .config import DownloaderConfig
from .frontier import UrlFrontier

__all__ = ["DownloaderConfig", "UrlFrontier"]
