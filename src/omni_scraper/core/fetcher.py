"""Asynchronous HTTP Fetcher with User-Agent rotation and synthetic HTML test fixtures."""

import time
from typing import Dict, List, Optional
import httpx
from pydantic import BaseModel, Field

from omni_scraper.utils.logger import get_logger
from omni_scraper.utils.user_agents import get_random_headers

logger = get_logger(__name__)


class FetchResponse(BaseModel):
    """Encapsulates HTTP fetch response payload and diagnostic metrics."""

    url: str
    status_code: int
    html: str
    elapsed_seconds: float
    is_success: bool
    headers: Dict[str, str] = Field(default_factory=dict)
    error_message: Optional[str] = None


class AsyncHttpFetcher:
    """High-throughput async HTTP client with automated header rotation."""

    def __init__(self, timeout_seconds: int = 15, rotate_headers: bool = True) -> None:
        self.timeout_seconds = timeout_seconds
        self.rotate_headers = rotate_headers

    async def fetch(self, url: str) -> FetchResponse:
        """Fetches page content via HTTP GET request."""
        # Handle synthetic offline URLs directly
        if url.startswith("mock://") or url.startswith("synthetic://"):
            return self._fetch_synthetic(url)

        headers = get_random_headers() if self.rotate_headers else {}
        start_t = time.time()

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True) as client:
                res = await client.get(url, headers=headers)
                elapsed = round(time.time() - start_t, 3)

                return FetchResponse(
                    url=url,
                    status_code=res.status_code,
                    html=res.text,
                    elapsed_seconds=elapsed,
                    is_success=res.status_code == 200,
                    headers=dict(res.headers),
                )
        except Exception as e:
            elapsed = round(time.time() - start_t, 3)
            logger.warning(f"Fetch failed for '{url}': {e}")
            return FetchResponse(
                url=url,
                status_code=500,
                html="",
                elapsed_seconds=elapsed,
                is_success=False,
                error_message=str(e),
            )

    def _fetch_synthetic(self, url: str) -> FetchResponse:
        """Returns deterministic synthetic HTML fixtures."""
        start_t = time.time()
        if "ecommerce" in url or "products" in url:
            html = SyntheticHtmlGenerator.get_ecommerce_catalog_html()
        elif "jobs" in url or "careers" in url:
            html = SyntheticHtmlGenerator.get_job_board_html()
        else:
            html = SyntheticHtmlGenerator.get_generic_article_html()

        return FetchResponse(
            url=url,
            status_code=200,
            html=html,
            elapsed_seconds=round(time.time() - start_t, 4),
            is_success=True,
            headers={"content-type": "text/html; charset=utf-8"},
        )


class SyntheticHtmlGenerator:
    """Generates realistic structured HTML for zero-network testing and demos."""

    @staticmethod
    def get_ecommerce_catalog_html() -> str:
        return """<!DOCTYPE html>
<html>
<head><title>ApexTech Electronics Store</title></head>
<body>
    <div class="product-grid">
        <div class="product-card" data-sku="SKU-1001">
            <h2 class="product-title"><a href="/products/quantum-x-laptop">Quantum-X Ultra Laptop</a></h2>
            <span class="product-price">$1,499.00</span>
            <div class="product-rating">4.8</div>
            <span class="product-stock in-stock">In Stock</span>
        </div>
        <div class="product-card" data-sku="SKU-1002">
            <h2 class="product-title"><a href="/products/aurora-wireless-headphones">Aurora Pro Wireless ANC Headphones</a></h2>
            <span class="product-price">$249.50</span>
            <div class="product-rating">4.6</div>
            <span class="product-stock in-stock">In Stock</span>
        </div>
        <div class="product-card" data-sku="SKU-1003">
            <h2 class="product-title"><a href="/products/apex-mechanical-keyboard">Apex RGB Mechanical Gaming Keyboard</a></h2>
            <span class="product-price">$129.99</span>
            <div class="product-rating">4.9</div>
            <span class="product-stock out-of-stock">Backorder</span>
        </div>
        <div class="product-card" data-sku="SKU-1004">
            <h2 class="product-title"><a href="/products/hyper-view-4k-monitor">HyperView 34-inch Curved 4K Monitor</a></h2>
            <span class="product-price">$689.00</span>
            <div class="product-rating">4.7</div>
            <span class="product-stock in-stock">In Stock</span>
        </div>
    </div>
    <div class="pagination">
        <a class="next-page" href="synthetic://ecommerce?page=2">Next Page ➔</a>
    </div>
</body>
</html>"""

    @staticmethod
    def get_job_board_html() -> str:
        return """<!DOCTYPE html>
<html>
<head><title>TechCareers Global Portal</title></head>
<body>
    <div class="jobs-container">
        <article class="job-card" data-job-id="job-901">
            <h3 class="job-title"><a href="/jobs/senior-ai-engineer">Senior Computer Vision & AI Engineer</a></h3>
            <span class="company-name">DeepVision Labs</span>
            <span class="job-location">Remote, US / EU</span>
            <span class="salary-range">$160,000 - $210,000</span>
        </article>
        <article class="job-card" data-job-id="job-902">
            <h3 class="job-title"><a href="/jobs/lead-data-engineer">Lead Data Platform & ETL Engineer</a></h3>
            <span class="company-name">DataScale Cloud</span>
            <span class="job-location">New York, NY (Hybrid)</span>
            <span class="salary-range">$150,000 - $190,000</span>
        </article>
        <article class="job-card" data-job-id="job-903">
            <h3 class="job-title"><a href="/jobs/fullstack-python-developer">Senior Python & FastAPI Full-Stack Architect</a></h3>
            <span class="company-name">NextGen AI Systems</span>
            <span class="job-location">Dubai, UAE / Remote</span>
            <span class="salary-range">$130,000 - $175,000</span>
        </article>
    </div>
</body>
</html>"""

    @staticmethod
    def get_generic_article_html() -> str:
        return """<!DOCTYPE html>
<html>
<head><title>AI Tech Trends 2026</title></head>
<body>
    <article class="main-article">
        <h1 class="article-title">The Rise of Autonomous Agentic Web Scraping</h1>
        <div class="author">Ahmed Khaled</div>
        <p class="summary">How AI agents and resilient ETL pipelines are reshaping web intelligence.</p>
    </article>
</body>
</html>"""
