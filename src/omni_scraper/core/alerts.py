"""Automated alerting and notification dispatcher for Telegram and Webhooks."""

from typing import Dict, Optional
import httpx
from omni_scraper.core.models import ScrapeJob
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)


class AlertDispatcher:
    """Dispatches notifications on scrape completion or critical ETL anomalies."""

    def __init__(
        self,
        telegram_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        webhook_url: Optional[str] = None,
    ) -> None:
        self.telegram_token = telegram_token
        self.telegram_chat_id = telegram_chat_id
        self.webhook_url = webhook_url

    async def notify_job_completed(self, job: ScrapeJob) -> None:
        """Sends job completion summary."""
        message = (
            f"🕸️ *Omni-Scraper Mission Complete*\n\n"
            f"• *Job ID*: `{job.id}`\n"
            f"• *Status*: `{job.status.value}`\n"
            f"• *URLs Crawled*: {job.processed_urls}/{job.total_urls}\n"
            f"• *Items Extracted*: *{job.items_extracted}*\n"
            f"• *Failed URLs*: {job.failed_urls}"
        )
        await self._send_telegram(message)
        await self._send_webhook({"event": "job_completed", "job": job.model_dump()})

    async def notify_anomaly(self, event_type: str, details: Dict) -> None:
        """Sends data drift or anti-bot anomaly alert."""
        message = f"⚠️ *Omni-Scraper Alert*: {event_type}\nDetails: `{details}`"
        await self._send_telegram(message)
        await self._send_webhook({"event": "anomaly_alert", "type": event_type, "details": details})

    async def _send_telegram(self, text: str) -> None:
        if not self.telegram_token or not self.telegram_chat_id:
            return

        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        payload = {
            "chat_id": self.telegram_chat_id,
            "text": text,
            "parse_mode": "Markdown",
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(url, json=payload)
                logger.info("Dispatched Telegram alert")
        except Exception as e:
            logger.warning(f"Failed to dispatch Telegram notification: {e}")

    async def _send_webhook(self, payload: dict) -> None:
        if not self.webhook_url:
            return

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(self.webhook_url, json=payload)
                logger.info(f"Dispatched Webhook event to {self.webhook_url}")
        except Exception as e:
            logger.warning(f"Failed to dispatch Webhook alert: {e}")
