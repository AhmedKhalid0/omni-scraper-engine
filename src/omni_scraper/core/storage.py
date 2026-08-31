"""SQLite repository with SHA-256 content deduplication and multi-format exporters."""

import contextlib
import csv
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

from omni_scraper.core.models import ExtractedItem, JobStatus, ScrapeJob
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)


class SQLiteScrapeRepository:
    """Persistent SQLite database manager for scrape jobs and deduplicated items."""

    def __init__(self, db_path: str | Path = "./data/omni_scraper.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextlib.contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Provides an isolated connection and guarantees immediate closure on exit."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    target_urls TEXT NOT NULL,
                    status TEXT NOT NULL,
                    total_urls INTEGER DEFAULT 0,
                    processed_urls INTEGER DEFAULT 0,
                    items_extracted INTEGER DEFAULT 0,
                    failed_urls INTEGER DEFAULT 0,
                    started_at TEXT,
                    completed_at TEXT,
                    error_message TEXT
                );

                CREATE TABLE IF NOT EXISTS extracted_items (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    url TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    data_json TEXT NOT NULL,
                    extracted_at TEXT NOT NULL,
                    FOREIGN KEY (job_id) REFERENCES jobs(id)
                );

                CREATE INDEX IF NOT EXISTS idx_items_job_id ON extracted_items(job_id);
                CREATE INDEX IF NOT EXISTS idx_items_hash ON extracted_items(content_hash);
            """)

    @staticmethod
    def compute_content_hash(data: Dict[str, Any]) -> str:
        """Computes deterministic SHA-256 fingerprint for deduplication."""
        serialized = json.dumps(data, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def save_job(self, job: ScrapeJob) -> None:
        """Upserts a scraping job record."""
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, name, target_urls, status, total_urls, processed_urls,
                    items_extracted, failed_urls, started_at, completed_at, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    processed_urls=excluded.processed_urls,
                    items_extracted=excluded.items_extracted,
                    failed_urls=excluded.failed_urls,
                    completed_at=excluded.completed_at,
                    error_message=excluded.error_message
            """,
                (
                    job.id,
                    job.name,
                    json.dumps(job.target_urls),
                    job.status.value,
                    job.total_urls,
                    job.processed_urls,
                    job.items_extracted,
                    job.failed_urls,
                    job.started_at,
                    job.completed_at,
                    job.error_message,
                ),
            )

    def get_job(self, job_id: str) -> Optional[ScrapeJob]:
        """Retrieves job metadata by ID."""
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if not row:
                return None
            return ScrapeJob(
                id=row["id"],
                name=row["name"],
                target_urls=json.loads(row["target_urls"]),
                status=JobStatus(row["status"]),
                total_urls=row["total_urls"],
                processed_urls=row["processed_urls"],
                items_extracted=row["items_extracted"],
                failed_urls=row["failed_urls"],
                started_at=row["started_at"],
                completed_at=row["completed_at"],
                error_message=row["error_message"],
            )

    def list_jobs(self, limit: int = 50) -> List[ScrapeJob]:
        """Lists recent scraping jobs."""
        with self._connection() as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY started_at DESC LIMIT ?", (limit,)).fetchall()
            return [
                ScrapeJob(
                    id=r["id"],
                    name=r["name"],
                    target_urls=json.loads(r["target_urls"]),
                    status=JobStatus(r["status"]),
                    total_urls=r["total_urls"],
                    processed_urls=r["processed_urls"],
                    items_extracted=r["items_extracted"],
                    failed_urls=r["failed_urls"],
                    started_at=r["started_at"],
                    completed_at=r["completed_at"],
                    error_message=r["error_message"],
                )
                for r in rows
            ]

    def save_items(self, job_id: str, items: List[Dict[str, Any]], page_url: str) -> Tuple[int, int]:
        """Saves extracted items with SHA-256 deduplication. Returns (new_saved, duplicates_skipped)."""
        new_count = 0
        dup_count = 0

        with self._connection() as conn:
            for item in items:
                chash = self.compute_content_hash(item)
                item_id = f"item_{chash[:12]}"
                data_str = json.dumps(item)

                try:
                    conn.execute(
                        """
                        INSERT INTO extracted_items (id, job_id, url, content_hash, data_json, extracted_at)
                        VALUES (?, ?, ?, ?, ?, datetime('now'))
                    """,
                        (item_id, job_id, page_url, chash, data_str),
                    )
                    new_count += 1
                except sqlite3.IntegrityError:
                    dup_count += 1

        return new_count, dup_count

    def get_items(self, job_id: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[ExtractedItem]:
        """Retrieves extracted records with optional job filter."""
        with self._connection() as conn:
            if job_id:
                rows = conn.execute(
                    "SELECT * FROM extracted_items WHERE job_id = ? ORDER BY extracted_at DESC LIMIT ? OFFSET ?",
                    (job_id, limit, offset),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM extracted_items ORDER BY extracted_at DESC LIMIT ? OFFSET ?",
                    (limit, offset),
                ).fetchall()

            return [
                ExtractedItem(
                    id=r["id"],
                    job_id=r["job_id"],
                    url=r["url"],
                    content_hash=r["content_hash"],
                    data=json.loads(r["data_json"]),
                    extracted_at=r["extracted_at"],
                )
                for r in rows
            ]

    def count_total_items(self) -> int:
        """Returns total unique extracted records across all jobs."""
        with self._connection() as conn:
            row = conn.execute("SELECT COUNT(*) as count FROM extracted_items").fetchone()
            return row["count"] if row else 0

    def export_to_csv(self, output_path: str | Path, job_id: Optional[str] = None) -> Path:
        """Exports extracted data rows to CSV spreadsheet."""
        items = self.get_items(job_id=job_id, limit=10000)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if not items:
            with open(path, "w", newline="", encoding="utf-8") as f:
                f.write("id,url,extracted_at\n")
            return path

        fieldnames = ["item_id", "url", "extracted_at"]
        data_keys = set()
        for it in items:
            data_keys.update(it.data.keys())
        fieldnames.extend(sorted(list(data_keys)))

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for it in items:
                row = {
                    "item_id": it.id,
                    "url": it.url,
                    "extracted_at": it.extracted_at,
                    **it.data,
                }
                writer.writerow(row)

        logger.info(f"Exported {len(items)} items to CSV: {path}")
        return path

    def export_to_jsonl(self, output_path: str | Path, job_id: Optional[str] = None) -> Path:
        """Exports extracted data rows to JSON Lines format."""
        items = self.get_items(job_id=job_id, limit=10000)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            for it in items:
                f.write(json.dumps({"id": it.id, "url": it.url, "extracted_at": it.extracted_at, **it.data}) + "\n")

        logger.info(f"Exported {len(items)} items to JSONL: {path}")
        return path
