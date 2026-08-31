"""Health and system telemetry route."""

from fastapi import APIRouter, Request
from omni_scraper import __version__
from omni_scraper.api.schemas import HealthResponse
from omni_scraper.core.storage import SQLiteScrapeRepository

router = APIRouter(prefix="/api/v1", tags=["Health & Telemetry"])


@router.get("/health", response_model=HealthResponse)
async def get_health(request: Request) -> HealthResponse:
    """Returns engine health, database status, and total extracted items."""
    settings = request.app.state.settings
    repo: SQLiteScrapeRepository = request.app.state.repository

    total_items = repo.count_total_items()

    return HealthResponse(
        status="healthy",
        version=__version__,
        environment=settings.app_env,
        total_items_indexed=total_items,
        database_status="connected (SQLite)",
    )
