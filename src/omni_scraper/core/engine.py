"""Crawler engine orchestrator managing asynchronous tasks, queues, and ETL lifecycle."""

import asyncio
from datetime import datetime, timezone
from typing import Callable, List, Optional
from pydantic import BaseModel

from omni_scraper.core.alerts import AlertDispatcher
from omni_scraper.core.extractor import DeclarativeExtractor
from omni_scraper.core.fetcher import AsyncHttpFetcher
from omni_scraper.core.models import (
    CrawlerConfig,
    ExtractionRule,
    JobStatus,
    ScrapeJob,
    ScrapeTargetSchema,
)
from omni_scraper.core.rate_limiter import TokenBucketRateLimiter
from omni_scraper.core.storage import SQLiteScrapeRepository
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)


class OmniCrawlerEngine:
    """Enterprise web crawler engine supporting concurrent fetching, parsing, and storage."""

    def __init__(
        self,
        repository: Optional[SQLiteScrapeRepository] = None,
        fetcher: Optional[AsyncHttpFetcher] = None,
        alerts: Optional[AlertDispatcher] = None,
    ) -> None:
        self.repository = repository or SQLiteScrapeRepository()
        self.fetcher = fetcher or AsyncHttpFetcher()
        self.alerts = alerts or AlertDispatcher()

    @staticmethod
    def get_preset_ecommerce_schema() -> ScrapeTargetSchema:
        """Returns standard e-commerce product catalog extraction schema."""
        return ScrapeTargetSchema(
            name="E-Commerce Product Catalog",
            item_container_selector=".product-card",
            rules=[
                ExtractionRule(field_name="title", selector=".product-title a", type_cast="str", required=True),
                ExtractionRule(field_name="product_url", selector=".product-title a", attribute="href", type_cast="str", required=False),
                ExtractionRule(field_name="price", selector=".product-price", type_cast="float", required=True),
                ExtractionRule(field_name="rating", selector=".product-rating", type_cast="float", required=False, default=0.0),
                ExtractionRule(field_name="in_stock", selector=".product-stock", type_cast="bool", required=False, default=True),
            ],
        )

    @staticmethod
    def get_preset_jobs_schema() -> ScrapeTargetSchema:
        """Returns standard job board extraction schema."""
        return ScrapeTargetSchema(
            name="Job Board Listings",
            item_container_selector=".job-card",
            rules=[
                ExtractionRule(field_name="title", selector=".job-title a", type_cast="str", required=True),
                ExtractionRule(field_name="company", selector=".company-name", type_cast="str", required=True),
                ExtractionRule(field_name="location", selector=".job-location", type_cast="str", required=False, default="Remote"),
                ExtractionRule(field_name="salary", selector=".salary-range", type_cast="str", required=False),
            ],
        )

    async def run_job(
        self,
        job_id: str,
        target_urls: List[str],
        schema: ScrapeTargetSchema,
        job_name: str = "Batch Web Extraction",
        config: Optional[CrawlerConfig] = None,
        on_progress_callback: Optional[Callable[[ScrapeJob], None]] = None,
    ) -> ScrapeJob:
        """Executes full scraping job asynchronously."""
        cfg = config or CrawlerConfig()
        limiter = TokenBucketRateLimiter(requests_per_second=1.0 / max(0.1, cfg.delay_seconds))
        extractor = DeclarativeExtractor(schema)

        job = ScrapeJob(
            id=job_id,
            name=job_name,
            target_urls=target_urls,
            status=JobStatus.RUNNING,
            total_urls=len(target_urls),
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        self.repository.save_job(job)

        semaphore = asyncio.Semaphore(cfg.concurrency)
        logger.info(f"Starting scraping job '{job_id}' ({len(target_urls)} URLs)")

        async def _process_url(url: str):
            async with semaphore:
                await limiter.acquire()
                res = await self.fetcher.fetch(url)

                if res.is_success and res.html:
                    items = extractor.extract(res.html, url)
                    new_saved, _ = self.repository.save_items(job_id, items, url)
                    job.items_extracted += new_saved
                    job.processed_urls += 1
                else:
                    job.failed_urls += 1
                    job.processed_urls += 1

                self.repository.save_job(job)
                if on_progress_callback:
                    on_progress_callback(job)

        tasks = [_process_url(u) for u in target_urls]
        await asyncio.gather(*tasks)

        job.status = JobStatus.COMPLETED if job.failed_urls < job.total_urls else JobStatus.FAILED
        job.completed_at = datetime.now(timezone.utc).isoformat()
        self.repository.save_job(job)

        # Dispatch completion alert
        await self.alerts.notify_job_completed(job)

        logger.info(f"Job '{job_id}' completed: {job.items_extracted} items extracted from {job.processed_urls} URLs")
        return job
