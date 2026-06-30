import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .concurrency import ConcurrencyLimiter
from .frontier import UrlFrontier

ProcessUrl = Callable[[str], Awaitable[None]]


@dataclass(slots=True)
class WorkerStats:
    worker_id: int
    processed_count: int = 0
    error_count: int = 0
    skipped_after_stop_count: int = 0


async def run_worker(
    worker_id: int,
    frontier: UrlFrontier,
    limiter: ConcurrencyLimiter,
    process_url: ProcessUrl,
    stop_event: asyncio.Event,
    dequeue_timeout_seconds: float = 0.25,
) -> WorkerStats:
    stats = WorkerStats(worker_id=worker_id)

    while not stop_event.is_set():
        url = await frontier.dequeue(timeout_seconds=dequeue_timeout_seconds)
        if url is None:
            continue

        try:
            if stop_event.is_set():
                stats.skipped_after_stop_count += 1
                continue

            async with limiter.acquire(url):
                if stop_event.is_set():
                    stats.skipped_after_stop_count += 1
                    continue

                await process_url(url)
            stats.processed_count += 1
        except Exception:
            stats.error_count += 1
        finally:
            frontier.task_done()

    return stats


def create_worker_tasks(
    worker_count: int,
    frontier: UrlFrontier,
    limiter: ConcurrencyLimiter,
    process_url: ProcessUrl,
    stop_event: asyncio.Event,
) -> list[asyncio.Task[WorkerStats]]:
    return [
        asyncio.create_task(
            run_worker(
                worker_id=worker_id,
                frontier=frontier,
                limiter=limiter,
                process_url=process_url,
                stop_event=stop_event,
            )
        )
        for worker_id in range(worker_count)
    ]
