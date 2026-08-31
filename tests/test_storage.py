"""Unit tests for SQLite storage, SHA-256 deduplication, and exporters."""

import tempfile
import unittest
from pathlib import Path
from omni_scraper.core.models import JobStatus, ScrapeJob
from omni_scraper.core.storage import SQLiteScrapeRepository


class TestStorage(unittest.TestCase):
    """Test cases for SQLite storage and deduplication."""

    def test_job_persistence_and_retrieval(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite"
            repo = SQLiteScrapeRepository(db_path=db_path)

            job = ScrapeJob(
                id="test-job-1",
                name="Test Scrape",
                target_urls=["https://example.com/1", "https://example.com/2"],
                status=JobStatus.RUNNING,
                total_urls=2,
            )
            repo.save_job(job)

            fetched = repo.get_job("test-job-1")
            self.assertIsNotNone(fetched)
            self.assertEqual(fetched.name, "Test Scrape")
            self.assertEqual(fetched.status, JobStatus.RUNNING)

    def test_sha256_content_deduplication(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite"
            repo = SQLiteScrapeRepository(db_path=db_path)

            items = [
                {"title": "Product A", "price": 100.0},
                {"title": "Product B", "price": 200.0},
            ]

            # First save
            new_1, dup_1 = repo.save_items("job-1", items, "https://example.com")
            self.assertEqual(new_1, 2)
            self.assertEqual(dup_1, 0)
            self.assertEqual(repo.count_total_items(), 2)

            # Second save with exact same items -> Should be skipped as duplicates
            new_2, dup_2 = repo.save_items("job-2", items, "https://example.com/page-2")
            self.assertEqual(new_2, 0)
            self.assertEqual(dup_2, 2)
            self.assertEqual(repo.count_total_items(), 2)

    def test_export_to_csv_and_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite"
            repo = SQLiteScrapeRepository(db_path=db_path)

            items = [{"title": "Product X", "price": 49.99}]
            repo.save_items("job-1", items, "https://example.com/product-x")

            csv_file = Path(tmp) / "export.csv"
            jsonl_file = Path(tmp) / "export.jsonl"

            repo.export_to_csv(csv_file)
            repo.export_to_jsonl(jsonl_file)

            self.assertTrue(csv_file.exists())
            self.assertTrue(jsonl_file.exists())
            self.assertGreater(csv_file.stat().st_size, 0)
            self.assertGreater(jsonl_file.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
