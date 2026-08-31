"""Declarative HTML parser and data extraction engine."""

import re
from typing import Any, Dict, List, Optional
from bs4 import BeautifulSoup

from omni_scraper.core.models import ExtractionRule, ScrapeTargetSchema
from omni_scraper.utils.logger import get_logger

logger = get_logger(__name__)


class DeclarativeExtractor:
    """Extracts structured items from HTML documents based on declarative schemas."""

    def __init__(self, schema: ScrapeTargetSchema) -> None:
        self.schema = schema

    def extract(self, html: str, page_url: str) -> List[Dict[str, Any]]:
        """Parses HTML and extracts all matching structured items."""
        soup = BeautifulSoup(html, "html.parser")
        containers = soup.select(self.schema.item_container_selector)
        results: List[Dict[str, Any]] = []

        for container in containers:
            item_data: Dict[str, Any] = {}
            is_valid = True

            for rule in self.schema.rules:
                val = self._extract_field(container, rule, page_url)
                if val is None and rule.required:
                    is_valid = False
                    break
                item_data[rule.field_name] = val if val is not None else rule.default

            if is_valid and item_data:
                results.append(item_data)

        return results

    def _extract_field(self, container: Any, rule: ExtractionRule, page_url: str) -> Any:
        """Extracts and casts a single field from container element."""
        element = container.select_one(rule.selector)
        if not element:
            return None

        # Extract attribute or inner text
        if rule.attribute:
            raw_text = element.get(rule.attribute, "")
        else:
            raw_text = element.get_text(strip=True)

        if not raw_text:
            return None

        # Clean and cast type
        return self._cast_value(raw_text, rule.type_cast)

    def _cast_value(self, val_str: str, target_type: str) -> Any:
        """Converts raw string value to target primitive type with data cleaning."""
        cleaned = val_str.strip()

        if target_type == "int":
            # Extract first numeric integer sequence
            digits = re.sub(r"[^\d]", "", cleaned)
            return int(digits) if digits else 0

        elif target_type == "float":
            # Extract decimal number (e.g. "$1,499.50" -> 1499.50)
            cleaned = cleaned.replace(",", "")
            match = re.search(r"[-+]?\d*\.?\d+", cleaned)
            return float(match.group(0)) if match else 0.0

        elif target_type == "bool":
            return cleaned.lower() in ["true", "1", "yes", "in stock", "available"]

        return cleaned

    def extract_next_page_url(self, html: str, next_page_selector: str = ".next-page, a[rel='next']") -> Optional[str]:
        """Extracts the pagination next page hyperlink if present."""
        soup = BeautifulSoup(html, "html.parser")
        next_elem = soup.select_one(next_page_selector)
        if next_elem and next_elem.get("href"):
            return str(next_elem.get("href"))
        return None
