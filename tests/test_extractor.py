"""Unit tests for declarative HTML parser, CSS selectors, and data casting."""

import unittest
from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.extractor import DeclarativeExtractor
from omni_scraper.core.fetcher import SyntheticHtmlGenerator


class TestExtractor(unittest.TestCase):
    """Test cases for declarative extractor."""

    def test_extract_ecommerce_products(self):
        schema = OmniCrawlerEngine.get_preset_ecommerce_schema()
        extractor = DeclarativeExtractor(schema)
        html = SyntheticHtmlGenerator.get_ecommerce_catalog_html()

        items = extractor.extract(html, "https://apextech.io/products")

        self.assertEqual(len(items), 4)
        self.assertEqual(items[0]["title"], "Quantum-X Ultra Laptop")
        self.assertEqual(items[0]["price"], 1499.0)
        self.assertEqual(items[0]["rating"], 4.8)
        self.assertTrue(items[0]["in_stock"])

    def test_extract_job_listings(self):
        schema = OmniCrawlerEngine.get_preset_jobs_schema()
        extractor = DeclarativeExtractor(schema)
        html = SyntheticHtmlGenerator.get_job_board_html()

        items = extractor.extract(html, "https://techcareers.com/jobs")

        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["title"], "Senior Computer Vision & AI Engineer")
        self.assertEqual(items[0]["company"], "DeepVision Labs")
        self.assertEqual(items[0]["location"], "Remote, US / EU")

    def test_type_casting(self):
        schema = OmniCrawlerEngine.get_preset_ecommerce_schema()
        extractor = DeclarativeExtractor(schema)

        self.assertEqual(extractor._cast_value("$1,299.99", "float"), 1299.99)
        self.assertEqual(extractor._cast_value("4,500 items", "int"), 4500)
        self.assertTrue(extractor._cast_value("In Stock", "bool"))
        self.assertFalse(extractor._cast_value("Sold Out", "bool"))


if __name__ == "__main__":
    unittest.main()
