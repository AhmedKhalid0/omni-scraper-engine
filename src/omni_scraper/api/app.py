"""FastAPI application factory and static dashboard mounting."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from omni_scraper import __version__
from omni_scraper.api.routes.data import router as data_router
from omni_scraper.api.routes.health import router as health_router
from omni_scraper.api.routes.jobs import router as jobs_router
from omni_scraper.core.alerts import AlertDispatcher
from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.fetcher import AsyncHttpFetcher
from omni_scraper.core.storage import SQLiteScrapeRepository
from omni_scraper.utils.config import Settings, get_settings
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup lifecycle."""
    logger.info("Initializing Omni-Scraper-Engine...")
    settings = get_settings()
    settings.ensure_directories()

    if not hasattr(app.state, "repository") or app.state.repository is None:
        app.state.repository = SQLiteScrapeRepository(db_path=settings.db_path)
    if not hasattr(app.state, "fetcher") or app.state.fetcher is None:
        app.state.fetcher = AsyncHttpFetcher(timeout_seconds=settings.default_request_timeout)
    if not hasattr(app.state, "alerts") or app.state.alerts is None:
        app.state.alerts = AlertDispatcher(
            telegram_token=settings.telegram_bot_token,
            telegram_chat_id=settings.telegram_chat_id,
            webhook_url=settings.webhook_alert_url,
        )
    if not hasattr(app.state, "engine") or app.state.engine is None:
        app.state.engine = OmniCrawlerEngine(
            repository=app.state.repository,
            fetcher=app.state.fetcher,
            alerts=app.state.alerts,
        )
        # Pre-seed initial sample data if empty
        if app.state.repository.count_total_items() == 0:
            logger.info("Pre-seeding initial demo crawl data...")
            await app.state.engine.run_job(
                job_id="seed-job-001",
                target_urls=["synthetic://ecommerce/catalog-page-1", "synthetic://ecommerce/catalog-page-2"],
                schema=app.state.engine.get_preset_ecommerce_schema(),
                job_name="Initial Seed E-Commerce Crawl",
            )

    logger.info(f"Omni-Scraper-Engine v{__version__} ready on {settings.host}:{settings.port}")
    yield
    logger.info("Shutting down Omni-Scraper-Engine...")


def create_app(
    settings: Optional[Settings] = None,
    repository: Optional[SQLiteScrapeRepository] = None,
    engine: Optional[OmniCrawlerEngine] = None,
) -> FastAPI:
    """Creates configured FastAPI dashboard instance."""
    app_settings = settings or get_settings()

    app = FastAPI(
        title="Omni-Scraper-Engine API",
        description="Enterprise Web Automation & Resilient ETL Data Extraction Pipeline",
        version=__version__,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.state.settings = app_settings
    if repository:
        app.state.repository = repository
    if engine:
        app.state.engine = engine

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount API routers
    app.include_router(health_router)
    app.include_router(jobs_router)
    app.include_router(data_router)

    # Static assets and template rendering
    web_dir = Path(__file__).parent.parent / "web"
    static_dir = web_dir / "static"
    templates_dir = web_dir / "templates"

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    templates = Jinja2Templates(directory=str(templates_dir)) if templates_dir.exists() else None

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def render_dashboard(request: Request):
        if templates:
            return templates.TemplateResponse(
                request=request,
                name="index.html",
                context={
                    "title": "Omni-Scraper | Resilient Web ETL & Data Studio",
                    "version": __version__,
                },
            )
        return HTMLResponse("<h1>Omni-Scraper-Engine API Active</h1><p>Visit <a href='/docs'>/docs</a></p>")

    return app
