"""Rich interactive Command Line Interface for Omni-Scraper-Engine."""

import asyncio
import sys
import uuid
from pathlib import Path
from typing import List, Optional
import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Force UTF-8 on Windows stdout/stderr
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from omni_scraper import __version__
from omni_scraper.core.engine import OmniCrawlerEngine
from omni_scraper.core.models import CrawlerConfig
from omni_scraper.core.storage import SQLiteScrapeRepository
from omni_scraper.utils.config import get_settings

app = typer.Typer(
    name="omni-scraper",
    help="Omni-Scraper-Engine: Enterprise Web Automation & Resilient ETL Data Extraction Pipeline CLI",
    add_completion=False,
)
console = Console(force_terminal=True)


@app.command("stats")
def show_stats():
    """Displays scraping engine configuration, database metrics, and deduplication records."""
    settings = get_settings()
    repo = SQLiteScrapeRepository(db_path=settings.db_path)

    total_items = repo.count_total_items()
    recent_jobs = repo.list_jobs(limit=5)

    table = Table(title="Omni-Scraper-Engine System Telemetry", show_header=True, header_style="bold cyan")
    table.add_column("Telemetry Metric", style="dim", width=28)
    table.add_column("Current Value", style="bold white")

    table.add_row("Version", __version__)
    table.add_row("Database Engine", "SQLite + WAL")
    table.add_row("Total Indexed Items", str(total_items))
    table.add_row("Recent Missions Executed", str(len(recent_jobs)))
    table.add_row("Default Concurrency", str(settings.default_concurrency))
    table.add_row("Deduplication Strategy", "SHA-256 Content-Hash")

    console.print(table)


@app.command("crawl")
def crawl_urls(
    urls: List[str] = typer.Argument(..., help="One or more URLs to crawl and extract"),
    schema: str = typer.Option("ecommerce", "--schema", "-s", help="Schema preset: 'ecommerce' | 'jobs'"),
    concurrency: int = typer.Option(5, "--concurrency", "-c", help="Concurrent worker tasks"),
):
    """Executes an asynchronous web scraping crawl across specified URLs."""
    engine = OmniCrawlerEngine()
    target_schema = engine.get_preset_jobs_schema() if schema == "jobs" else engine.get_preset_ecommerce_schema()
    job_id = f"cli-{uuid.uuid4().hex[:8]}"

    with console.status(f"[bold cyan]Crawling {len(urls)} target URLs with schema '{schema}'..."):
        job = asyncio.run(
            engine.run_job(
                job_id=job_id,
                target_urls=urls,
                schema=target_schema,
                job_name=f"CLI {schema.capitalize()} Crawl",
                config=CrawlerConfig(concurrency=concurrency),
            )
        )

    console.print(f"\n[bold green][OK] Crawl Mission Complete![/bold green]")
    console.print(f"  • Job ID: [cyan]{job.id}[/cyan]")
    console.print(f"  • URLs Processed: [white]{job.processed_urls}/{job.total_urls}[/white]")
    console.print(f"  • Extracted Items: [green]{job.items_extracted}[/green]")
    console.print(f"  • Failed URLs: [red]{job.failed_urls}[/red]")


@app.command("export")
def export_data(
    output_path: Path = typer.Option(Path("./outputs/extracted_data.csv"), "--output", "-o", help="Output file path (.csv or .jsonl)"),
    job_id: Optional[str] = typer.Option(None, "--job-id", "-j", help="Filter by specific job ID"),
):
    """Exports indexed items to CSV spreadsheet or JSON Lines file."""
    repo = SQLiteScrapeRepository()
    if str(output_path).endswith(".jsonl"):
        out = repo.export_to_jsonl(output_path, job_id=job_id)
    else:
        out = repo.export_to_csv(output_path, job_id=job_id)

    console.print(f"[bold green][OK] Data exported successfully:[/bold green] [cyan]{out}[/cyan]")


@app.command("serve")
def start_server(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Bind host address"),
    port: int = typer.Option(8096, "--port", "-p", help="Bind TCP port"),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload"),
):
    """Starts the FastAPI Web Automation & ETL Dashboard."""
    console.print(f"[bold purple]Starting Omni-Scraper Studio at http://{host}:{port}[/bold purple]")
    uvicorn.run("omni_scraper.api.app:create_app", host=host, port=port, reload=reload, factory=True)


@app.command("demo")
def run_demo():
    """Runs a complete self-contained web scraping & ETL data extraction demonstration."""
    console.print("[bold purple]Running Omni-Scraper-Engine Autonomous Demo...[/bold purple]\n")

    # 1. Crawl E-Commerce
    crawl_urls(
        urls=["synthetic://ecommerce/page-1", "synthetic://ecommerce/page-2"],
        schema="ecommerce",
        concurrency=4,
    )

    # 2. Crawl Job Board
    console.print()
    crawl_urls(
        urls=["synthetic://jobs/listings-1"],
        schema="jobs",
        concurrency=2,
    )

    console.print("\n[bold green][OK] Demonstration completed successfully![/bold green]")


if __name__ == "__main__":
    app()
