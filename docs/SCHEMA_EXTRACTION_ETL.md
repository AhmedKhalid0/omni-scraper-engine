# Schema-Driven Extraction & Deduplication ETL

Author: Ahmed Khaled (Ahmed Algendy)  
Email: contact@ahmedalgendy.com  
GitHub: [https://github.com/AhmedKhalid0](https://github.com/AhmedKhalid0)  
Website: [https://ahmedalgendy.com](https://ahmedalgendy.com)  

---

## 1. Structured ETL Architecture

```mermaid
flowchart LR
    URLQueue[Target URL Ingestion] --> AsyncFetch[Async HTTP Fetcher + Proxy Pool]
    AsyncFetch --> Parser[XPath / CSS Selector Extractor]
    Parser --> SchemaValidator[Pydantic Schema Type-Casting]
    SchemaValidator --> Deduplicator{SHA-256 Checksum Exists?}
    Deduplicator -->|No| SQLite[SQLite / PostgreSQL Data Lake]
    Deduplicator -->|Yes| Skip[Omit Duplicate]
    SQLite --> Exporter[CSV / JSONL / REST Export]
```

---

## 2. Cryptographic Deduplication

Every extracted record's core fields are normalized and hashed via SHA-256 to guarantee zero duplicate rows across recurring scrape jobs.
