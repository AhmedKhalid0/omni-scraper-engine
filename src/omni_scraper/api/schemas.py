"""Pydantic request and response schemas for REST API endpoints."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from omni_scraper.core.models import JobStatus, ScrapeTargetSchema


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    total_items_indexed: int
    database_status: str


class CreateJobRequest(BaseModel):
    name: str = "Automated Extraction Mission"
    target_urls: List[str] = Field(..., min_length=1)
    schema_preset: str = Field("ecommerce", description="Preset schema: 'ecommerce' | 'jobs'")
    concurrency: int = 5
    delay_seconds: float = 0.5


class JobSummaryResponse(BaseModel):
    id: str
    name: str
    status: JobStatus
    total_urls: int
    processed_urls: int
    items_extracted: int
    failed_urls: int
    started_at: Optional[str]
    completed_at: Optional[str]


class ExtractedItemResponse(BaseModel):
    id: str
    job_id: str
    url: str
    content_hash: str
    data: Dict[str, Any]
    extracted_at: str


class DataListResponse(BaseModel):
    total_items: int
    items: List[ExtractedItemResponse]
