import asyncio
from pathlib import Path

from downloader import (
    DownloaderConfig,
    format_download_result,
    format_download_summary,
    run_downloader,
)

SEED_URLS = (
    "https://example.com/",
    "https://www.iana.org/",
    "https://www.python.org/",
    "https://www.wikipedia.org/",
)


async def main() -> None:
    config = DownloaderConfig(
        duration_seconds=30.0,
        global_concurrency=300,
        per_domain_concurrency=75,
        output_dir=Path("downloads"),
    )
    result = await run_downloader(SEED_URLS, config)

    for download in result.downloads:
        print(format_download_result(download))
        print()

    if result.summary is not None and result.run_stats is not None:
        print(
            format_download_summary(
                result.summary,
                result.run_stats.elapsed_seconds,
            )
        )
        print(f"Failures: {len(result.failures)}")
        print(f"Discovered URLs accepted: {result.discovered_url_count}")


if __name__ == "__main__":
    asyncio.run(main())
