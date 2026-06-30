from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class RetryPolicy:
    max_retries: int = 0

    @property
    def max_attempts(self) -> int:
        return self.max_retries + 1


@dataclass(slots=True, frozen=True)
class DownloadFailure:
    url: str
    attempts: int
    reason: str
    message: str
