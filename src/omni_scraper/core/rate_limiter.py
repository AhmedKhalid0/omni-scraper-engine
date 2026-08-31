"""Adaptive Rate Limiting, token bucket throttling, and exponential backoff retry engine."""

import asyncio
import random
import time
from typing import Callable, Coroutine, TypeVar
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)
T = TypeVar("T")


class TokenBucketRateLimiter:
    """Polite concurrency and rate throttle limiter."""

    def __init__(self, requests_per_second: float = 2.0) -> None:
        self.rate = requests_per_second
        self.capacity = max(1.0, requests_per_second)
        self.tokens = self.capacity
        self.last_update = time.time()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Waits asynchronously until a token becomes available."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens < 1.0:
                wait_time = (1.0 - self.tokens) / self.rate
                await asyncio.sleep(wait_time)
                self.tokens = 0.0
                self.last_update = time.time()
            else:
                self.tokens -= 1.0


class AdaptiveRetryExecutor:
    """Executes asynchronous tasks with exponential backoff and randomized jitter."""

    @staticmethod
    async def execute_with_retry(
        func: Callable[[], Coroutine[None, None, T]],
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 10.0,
    ) -> T:
        """Runs coroutine with exponential retry policy."""
        attempt = 1
        while True:
            try:
                return await func()
            except Exception as e:
                if attempt >= max_attempts:
                    logger.error(f"Task failed permanently after {max_attempts} attempts: {e}")
                    raise

                # Exponential backoff + Full Jitter
                delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
                jitter = random.uniform(0.1, delay)
                total_wait = delay + jitter

                logger.warning(
                    f"Attempt {attempt}/{max_attempts} failed ({e}). "
                    f"Retrying in {total_wait:.2f}s..."
                )
                await asyncio.sleep(total_wait)
                attempt += 1
