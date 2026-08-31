"""Extracted data retrieval and CSV/JSONL file download endpoints."""

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse

from omni_scraper.api.schemas import DataListResponse, ExtractedItemResponse
from omni_scraper.core.storage import SQLiteScrapeRepository

router = APIRouter(prefix="/api/v1/data", tags=["Extracted Data"])


@router.get("", response_model=DataListResponse)
async def list_extracted_data(
    request: Request,
    job_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> DataListResponse:
    """Lists extracted items with pagination and job filtering."""
    repo: SQLiteScrapeRepository = request.app.state.repository
    items = repo.get_items(job_id=job_id, limit=limit, offset=offset)
    total = repo.count_total_items()

    return DataListResponse(
        total_items=total,
        items=[
            ExtractedItemResponse(
                id=it.id,
                job_id=it.job_id,
                url=it.url,
                content_hash=it.content_hash,
                data=it.data,
                extracted_at=it.extracted_at,
            )
            for it in items
        ],
    )


@router.get("/export/csv")
async def export_csv(request: Request, job_id: Optional[str] = None):
    """Exports extracted records to CSV spreadsheet."""
    repo: SQLiteScrapeRepository = request.app.state.repository
    settings = request.app.state.settings
    settings.ensure_directories()

    filename = f"export_{job_id or 'all'}.csv"
    output_path = settings.outputs_dir / filename

    repo.export_to_csv(output_path, job_id=job_id)

    return FileResponse(
        path=str(output_path),
        media_type="text/csv",
        filename=filename,
    )


@router.get("/export/jsonl")
async def export_jsonl(request: Request, job_id: Optional[str] = None):
    """Exports extracted records to JSON Lines format."""
    repo: SQLiteScrapeRepository = request.app.state.repository
    settings = request.app.state.settings
    settings.ensure_directories()

    filename = f"export_{job_id or 'all'}.jsonl"
    output_path = settings.outputs_dir / filename

    repo.export_to_jsonl(output_path, job_id=job_id)

    return FileResponse(
        path=str(output_path),
        media_type="application/x-ndjson",
        filename=filename,
    )
