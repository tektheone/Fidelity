import asyncio
from collections.abc import Iterable


class UrlFrontier:
    """Bounded async queue for URLs waiting to be downloaded."""

    def __init__(self, max_size: int) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue(maxsize=max_size)

    @property
    def size(self) -> int:
        return self._queue.qsize()

    async def seed(self, urls: Iterable[str]) -> None:
        for url in urls:
            await self.enqueue(url)

    async def enqueue(self, url: str) -> None:
        await self._queue.put(url)

    async def dequeue(self, timeout_seconds: float = 0.25) -> str | None:
        try:
            return await asyncio.wait_for(
                self._queue.get(),
                timeout=timeout_seconds,
            )
        except TimeoutError:
            return None

    def task_done(self) -> None:
        self._queue.task_done()
