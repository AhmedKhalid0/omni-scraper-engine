# Architectural Design: Omni-Scraper-Engine (Enterprise Web Automation & Resilient ETL Pipeline)

Author: Ahmed Khaled (Ahmed Algendy)  
Email: contact@ahmedalgendy.com  
GitHub: [https://github.com/AhmedKhalid0](https://github.com/AhmedKhalid0)  
Website: [https://ahmedalgendy.com](https://ahmedalgendy.com)  

---

## 1. System Overview

**Omni-Scraper-Engine** is a high-throughput, fault-tolerant Web Automation and ETL Data Extraction platform. It automates large-scale data collection from e-commerce stores, job portals, real estate directories, and financial portals while mitigating anti-bot measures, rate-limiting hurdles, and schema drift.

```mermaid
flowchart TD
    subgraph Ingestion ["1. Multi-Target Fetcher & Resilience"]
        A["Target URLs / Scraping Job"] --> B["AsyncHttpFetcher (httpx)"]
        B --> C["User-Agent & Header Rotation Pool"]
        C --> D["TokenBucket Rate Limiter"]
        D --> E["Adaptive Retry Engine<br/>(Exponential Backoff + Jitter)"]
    end

    subgraph Extraction ["2. Declarative Schema Parsing & Validation"]
        E --> F["HTML Response Payload"]
        F --> G["DeclarativeExtractor (BeautifulSoup4)"]
        G --> H1["CSS Selector Engine"]
        G --> H2["Attribute / Text Extraction"]
        G --> H3["Type Coercion & Normalization<br/>(int / float / bool / str)"]
    end

    subgraph Storage ["3. Data Lake & Deduplication Engine"]
        H1 & H2 & H3 --> I["SHA-256 Content Fingerprint Generator"]
        I --> J[("SQLite Database<br/>WAL Mode & Unique Indices")]
        J --> K1["JSONL Exporter"]
        J --> K2["CSV Spreadsheet Exporter"]
    end

    subgraph Delivery ["4. API & Alert Dispatcher"]
        J --> L["FastAPI REST Endpoints & Web Dashboard"]
        I --> M["AlertDispatcher<br/>(Telegram Bot & Webhooks)"]
    end
```

---

## 2. Core Architectural Pillars

### 2.1 Resilient Asynchronous Fetching (`src/omni_scraper/core/fetcher.py`)
* **Header & Fingerprint Rotation**: Injects realistic browser fingerprints (`Sec-Ch-Ua`, `Sec-Fetch-Dest`, `Accept-Language`, modern Chrome/Firefox User-Agents) to avoid heuristic IP throttling.
* **Synthetic Offline Generator**: Deterministic HTML fixtures (`synthetic://ecommerce`, `synthetic://jobs`) providing isolated testing environments without network bottlenecks.

### 2.2 Adaptive Rate Limiting (`src/omni_scraper/core/rate_limiter.py`)
* **Token Bucket Algorithm**: Restricts requests per second dynamically per domain.
* **Full-Jitter Exponential Backoff**: Mitigates thundering herd problems on HTTP 429 / 503 status responses.

### 2.3 Declarative Schema Extraction (`src/omni_scraper/core/extractor.py`)
* **Declarative Rules**: Decouples extraction rules from scraper code, allowing dynamic configuration for products, jobs, and articles.
* **Strict Type Coercion**: Automatically cleans dirty currency strings (e.g. `"$1,499.00"` $\to$ `1499.0`), numeric quantities, and availability booleans.

### 2.4 SHA-256 Content Deduplication (`src/omni_scraper/core/storage.py`)
* Computes deterministic SHA-256 fingerprints of extracted payloads:
  $$\text{Hash} = \text{SHA256}(\text{JSON}(\text{item\_data}))$$
* Bypasses duplicate writes during re-crawls, maintaining a clean, deduplicated data lake.

---

## 3. Communication Protocols & REST API

| Endpoint | Method | Purpose | Response Schema |
| :--- | :--- | :--- | :--- |
| `/api/v1/health` | `GET` | Health check, indexed items count, DB status | `HealthResponse` |
| `/api/v1/jobs` | `GET` | List recent scraping missions and progress | `List[JobSummaryResponse]` |
| `/api/v1/jobs` | `POST` | Launch an asynchronous crawling job | `JobSummaryResponse` |
| `/api/v1/jobs/{id}` | `GET` | Retrieve single job metadata | `JobSummaryResponse` |
| `/api/v1/data` | `GET` | Query extracted records with pagination | `DataListResponse` |
| `/api/v1/data/export/csv` | `GET` | Download extracted data as CSV | `FileResponse` (`text/csv`) |
| `/api/v1/data/export/jsonl` | `GET` | Download extracted data as JSONL | `FileResponse` (`application/x-ndjson`) |
| `/` | `GET` | Interactive Web Dashboard | HTML / CSS / JS |
