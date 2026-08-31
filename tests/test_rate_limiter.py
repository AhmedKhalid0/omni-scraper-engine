"""Unit tests for token bucket rate limiter and retry executor."""

import unittest
from omni_scraper.core.rate_limiter import AdaptiveRetryExecutor, TokenBucketRateLimiter


class TestRateLimiter(unittest.IsolatedAsyncioTestCase):
    """Test cases for rate limiter."""

    async def test_token_bucket_acquisition(self):
        limiter = TokenBucketRateLimiter(requests_per_second=10.0)
        # Acquire 3 tokens quickly
        await limiter.acquire()
        await limiter.acquire()
        await limiter.acquire()
        self.assertLess(limiter.tokens, limiter.capacity)

    async def test_retry_executor_success_on_retry(self):
        attempts = 0

        async def flaky_task():
            nonlocal attempts
            attempts += 1
            if attempts < 2:
                raise ValueError("Transient error")
            return "SUCCESS"

        res = await AdaptiveRetryExecutor.execute_with_retry(flaky_task, max_attempts=3, base_delay=0.01)
        self.assertEqual(res, "SUCCESS")
        self.assertEqual(attempts, 2)


if __name__ == "__main__":
    unittest.main()
