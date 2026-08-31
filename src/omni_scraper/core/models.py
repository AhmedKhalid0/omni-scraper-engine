"""Pydantic data models and schemas for scraping jobs, extraction rules, and items."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ExtractionRule(BaseModel):
    """Declarative selector rule for extracting an individual data field."""

    field_name: str
    selector: str = Field(..., description="CSS selector relative to container")
    attribute: Optional[str] = Field(None, description="Optional HTML attribute (e.g. href, src, data-id)")
    type_cast: str = Field("str", description="Target type: str | int | float | bool")
    required: bool = True
    default: Any = None


class ScrapeTargetSchema(BaseModel):
    """Schema blueprint for scraping a specific website format."""

    name: str
    item_container_selector: str = Field(..., description="Parent container selector for repeated items")
    rules: List[ExtractionRule]


class ExtractedItem(BaseModel):
    """Single extracted and validated record."""

    id: str
    job_id: str
    url: str
    content_hash: str
    data: Dict[str, Any]
    extracted_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ScrapeJob(BaseModel):
    """Lifecycle and progress metadata of an automated scraping mission."""

    id: str
    name: str
    target_urls: List[str]
    status: JobStatus = JobStatus.PENDING
    total_urls: int = 0
    processed_urls: int = 0
    items_extracted: int = 0
    failed_urls: int = 0
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class CrawlerConfig(BaseModel):
    """Execution parameters for crawler engine."""

    concurrency: int = 5
    request_timeout: int = 15
    retry_attempts: int = 3
    delay_seconds: float = 0.5
    rotate_user_agents: bool = True
    follow_pagination: bool = False
    max_pages: int = 5
