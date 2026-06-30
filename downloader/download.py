import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .html_filter import is_html_content_type


@dataclass(slots=True, frozen=True)
class DownloadResult:
    url: str
    destination_path: Path
    size_bytes: int
    elapsed_seconds: float

    @property
    def size_kb(self) -> float:
        return self.size_bytes / 1024

    @property
    def speed_kb_per_second(self) -> float:
        return self.size_kb / self.elapsed_seconds


async def download_html_page(
    session: Any,
    url: str,
    destination_path: Path,
    chunk_size_bytes: int = 64 * 1024,
) -> DownloadResult | None:
    started_at = time.monotonic()

    async with session.get(url) as response:
        if response.status < 200 or response.status >= 300:
            return None

        if not is_html_content_type(response.headers.get("Content-Type")):
            return None

        destination_path.parent.mkdir(parents=True, exist_ok=True)
        size_bytes = 0

        try:
            with destination_path.open("wb") as output_file:
                async for chunk in response.content.iter_chunked(
                    chunk_size_bytes
                ):
                    if not chunk:
                        continue

                    output_file.write(chunk)
                    size_bytes += len(chunk)
        except Exception:
            destination_path.unlink(missing_ok=True)
            raise

    elapsed_seconds = max(time.monotonic() - started_at, 1e-9)
    return DownloadResult(
        url=url,
        destination_path=destination_path,
        size_bytes=size_bytes,
        elapsed_seconds=elapsed_seconds,
    )
