"""Unit tests for asynchronous HTTP fetcher and synthetic fixtures."""

import unittest
from omni_scraper.core.fetcher import AsyncHttpFetcher, SyntheticHtmlGenerator


class TestFetcher(unittest.IsolatedAsyncioTestCase):
    """Test cases for fetcher module."""

    async def test_synthetic_ecommerce_fetch(self):
        fetcher = AsyncHttpFetcher()
        res = await fetcher.fetch("synthetic://ecommerce/catalog")

        self.assertTrue(res.is_success)
        self.assertEqual(res.status_code, 200)
        self.assertIn("product-card", res.html)
        self.assertIn("Quantum-X Ultra Laptop", res.html)

    async def test_synthetic_jobs_fetch(self):
        fetcher = AsyncHttpFetcher()
        res = await fetcher.fetch("synthetic://jobs/careers")

        self.assertTrue(res.is_success)
        self.assertEqual(res.status_code, 200)
        self.assertIn("job-card", res.html)
        self.assertIn("Senior Computer Vision", res.html)

    def test_synthetic_html_generator(self):
        html = SyntheticHtmlGenerator.get_ecommerce_catalog_html()
        self.assertGreater(len(html), 100)
        self.assertIn("ApexTech", html)


if __name__ == "__main__":
    unittest.main()
