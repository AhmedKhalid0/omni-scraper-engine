"""Unit tests for OmniCrawlerEngine orchestration and end-to-end job execution."""

import tempfile
import unittest
from pathlib import Path

from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.fetcher import AsyncHttpFetcher
from omni_scraper.core.models import CrawlerConfig, JobStatus
from omni_scraper.core.storage import SQLiteScrapeRepository


class TestEngine(unittest.IsolatedAsyncioTestCase):
    """Test cases for crawler engine."""

    async def test_run_synthetic_ecommerce_crawl(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "engine_test.sqlite"
            repo = SQLiteScrapeRepository(db_path=db_path)
            fetcher = AsyncHttpFetcher()
            engine = OmniCrawlerEngine(repository=repo, fetcher=fetcher)

            urls = [
                "synthetic://ecommerce/catalog-page-1",
                "synthetic://ecommerce/catalog-page-2",
            ]
            schema = engine.get_preset_ecommerce_schema()

            job = await engine.run_job(
                job_id="job-unit-001",
                target_urls=urls,
                schema=schema,
                job_name="Test E-Commerce Extraction",
                config=CrawlerConfig(concurrency=2, delay_seconds=0.01),
            )

            self.assertEqual(job.status, JobStatus.COMPLETED)
            self.assertEqual(job.processed_urls, 2)
            self.assertGreater(job.items_extracted, 0)
            self.assertEqual(job.failed_urls, 0)

            # Check database records
            items = repo.get_items(job_id="job-unit-001")
            self.assertGreater(len(items), 0)
            self.assertIn("Quantum-X Ultra Laptop", [it.data.get("title") for it in items])


if __name__ == "__main__":
    unittest.main()
