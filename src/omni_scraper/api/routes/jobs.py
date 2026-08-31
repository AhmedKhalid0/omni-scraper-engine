"""Scraping job execution and monitoring endpoints."""

import uuid
from typing import List
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status

from omni_scraper.api.schemas import CreateJobRequest, JobSummaryResponse
from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.models import CrawlerConfig, JobStatus, ScrapeJob
from omni_scraper.core.storage import SQLiteScrapeRepository

router = APIRouter(prefix="/api/v1/jobs", tags=["Scrape Jobs"])


@router.post("", response_model=JobSummaryResponse, status_code=status.HTTP_201_CREATED)
async def launch_job(req: CreateJobRequest, request: Request, background_tasks: BackgroundTasks) -> JobSummaryResponse:
    """Launches an asynchronous web scraping mission."""
    engine: OmniCrawlerEngine = request.app.state.engine
    repo: SQLiteScrapeRepository = request.app.state.repository

    job_id = f"job-{uuid.uuid4().hex[:8]}"

    # Resolve schema preset
    if req.schema_preset == "jobs":
        schema = engine.get_preset_jobs_schema()
    else:
        schema = engine.get_preset_ecommerce_schema()

    config = CrawlerConfig(
        concurrency=req.concurrency,
        delay_seconds=req.delay_seconds,
    )

    # Launch in background
    async def _execute():
        await engine.run_job(
            job_id=job_id,
            target_urls=req.target_urls,
            schema=schema,
            job_name=req.name,
            config=config,
        )

    background_tasks.add_task(_execute)

    return JobSummaryResponse(
        id=job_id,
        name=req.name,
        status=JobStatus.RUNNING,
        total_urls=len(req.target_urls),
        processed_urls=0,
        items_extracted=0,
        failed_urls=0,
        started_at=None,
        completed_at=None,
    )


@router.get("", response_model=List[JobSummaryResponse])
async def list_jobs(request: Request, limit: int = 50) -> List[JobSummaryResponse]:
    """Lists recent scraping jobs and their progress."""
    repo: SQLiteScrapeRepository = request.app.state.repository
    jobs = repo.list_jobs(limit=limit)
    return [
        JobSummaryResponse(
            id=j.id,
            name=j.name,
            status=j.status,
            total_urls=j.total_urls,
            processed_urls=j.processed_urls,
            items_extracted=j.items_extracted,
            failed_urls=j.failed_urls,
            started_at=j.started_at,
            completed_at=j.completed_at,
        )
        for j in jobs
    ]


@router.get("/{job_id}", response_model=JobSummaryResponse)
async def get_job(job_id: str, request: Request) -> JobSummaryResponse:
    """Retrieves single scraping job metadata."""
    repo: SQLiteScrapeRepository = request.app.state.repository
    job = repo.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    return JobSummaryResponse(
        id=job.id,
        name=job.name,
        status=job.status,
        total_urls=job.total_urls,
        processed_urls=job.processed_urls,
        items_extracted=job.items_extracted,
        failed_urls=job.failed_urls,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )
