import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .concurrency import ConcurrencyLimiter
from .frontier import UrlFrontier
from .worker import WorkerStats, create_worker_tasks

ProcessUrl = Callable[[str], Awaitable[None]]


@dataclass(slots=True)
class RunStats:
    configured_duration_seconds: float
    elapsed_seconds: float
    worker_stats: list[WorkerStats]

    @property
    def processed_count(self) -> int:
        return sum(stats.processed_count for stats in self.worker_stats)

    @property
    def error_count(self) -> int:
        return sum(stats.error_count for stats in self.worker_stats)

    @property
    def skipped_after_stop_count(self) -> int:
        return sum(
            stats.skipped_after_stop_count for stats in self.worker_stats
        )


async def run_for_duration(
    duration_seconds: float,
    worker_count: int,
    frontier: UrlFrontier,
    limiter: ConcurrencyLimiter,
    process_url: ProcessUrl,
) -> RunStats:
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be greater than 0")

    stop_event = asyncio.Event()
    started_at = time.monotonic()
    worker_tasks = create_worker_tasks(
        worker_count=worker_count,
        frontier=frontier,
        limiter=limiter,
        process_url=process_url,
        stop_event=stop_event,
    )

    try:
        await asyncio.sleep(duration_seconds)
    finally:
        stop_event.set()

    worker_stats = await asyncio.gather(*worker_tasks)
    elapsed_seconds = time.monotonic() - started_at

    return RunStats(
        configured_duration_seconds=duration_seconds,
        elapsed_seconds=elapsed_seconds,
        worker_stats=list(worker_stats),
    )
