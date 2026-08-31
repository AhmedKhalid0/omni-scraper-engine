"""Integration tests for FastAPI REST endpoints in Omni-Scraper-Engine."""

import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

from omni_scraper.api.app import create_app
from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.fetcher import AsyncHttpFetcher
from omni_scraper.core.storage import SQLiteScrapeRepository
from omni_scraper.utils.config import Settings


class TestAPI(unittest.TestCase):
    """Test cases for REST API endpoints."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmp_dir.name) / "api_test.sqlite"
        outputs_dir = Path(self.tmp_dir.name) / "outputs"

        settings = Settings(app_env="testing", db_path=db_path, outputs_dir=outputs_dir)
        settings.ensure_directories()

        repo = SQLiteScrapeRepository(db_path=db_path)
        fetcher = AsyncHttpFetcher()
        engine = OmniCrawlerEngine(repository=repo, fetcher=fetcher)

        self.app = create_app(settings=settings, repository=repo, engine=engine)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_health_endpoint(self):
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["environment"], "testing")

    def test_jobs_list_endpoint(self):
        res = self.client.get("/api/v1/jobs")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)

    def test_create_job_endpoint(self):
        payload = {
            "name": "API Test E-Commerce Crawl",
            "target_urls": ["synthetic://ecommerce/test-page-1"],
            "schema_preset": "ecommerce",
            "concurrency": 2,
            "delay_seconds": 0.01,
        }
        res = self.client.post("/api/v1/jobs", json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("job-", data["id"])
        self.assertEqual(data["total_urls"], 1)

    def test_data_export_csv_endpoint(self):
        res = self.client.get("/api/v1/data/export/csv")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["content-type"], "text/csv; charset=utf-8")


if __name__ == "__main__":
    unittest.main()
