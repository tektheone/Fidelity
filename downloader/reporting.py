from collections.abc import Iterable
from dataclasses import dataclass

from .download import DownloadResult


@dataclass(slots=True, frozen=True)
class DownloadSummary:
    page_count: int
    total_kb: float
    average_speed_kb_per_second: float
    aggregate_throughput_kb_per_second: float


def summarize_downloads(
    results: Iterable[DownloadResult],
    elapsed_seconds: float,
) -> DownloadSummary:
    completed = list(results)
    page_count = len(completed)
    total_kb = sum(result.size_kb for result in completed)

    if page_count == 0:
        average_speed = 0.0
    else:
        average_speed = (
            sum(result.speed_kb_per_second for result in completed)
            / page_count
        )

    aggregate_throughput = (
        total_kb / elapsed_seconds if elapsed_seconds > 0 else 0.0
    )

    return DownloadSummary(
        page_count=page_count,
        total_kb=total_kb,
        average_speed_kb_per_second=average_speed,
        aggregate_throughput_kb_per_second=aggregate_throughput,
    )


def format_download_result(result: DownloadResult) -> str:
    return "\n".join(
        (
            f"URL: {result.url}",
            f"Size KB: {result.size_kb:.2f}",
            f"Location: {result.destination_path}",
            f"Speed KB/s: {result.speed_kb_per_second:.2f}",
        )
    )


def format_download_summary(
    summary: DownloadSummary,
    elapsed_seconds: float,
) -> str:
    return "\n".join(
        (
            f"Pages downloaded: {summary.page_count}",
            f"Total KB downloaded: {summary.total_kb:.2f}",
            "Average speed KB/s: "
            f"{summary.average_speed_kb_per_second:.2f}",
            "Aggregate throughput KB/s: "
            f"{summary.aggregate_throughput_kb_per_second:.2f}",
            f"Elapsed seconds: {elapsed_seconds:.2f}",
        )
    )
