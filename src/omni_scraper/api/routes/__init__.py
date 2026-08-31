"""API routers package."""

from omni_scraper.api.routes.health import router as health_router
from omni_scraper.api.routes.jobs import router as jobs_router
from omni_scraper.api.routes.data import router as data_router

__all__ = ["health_router", "jobs_router", "data_router"]
