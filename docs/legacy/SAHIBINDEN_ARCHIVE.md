# Sahibinden Pipeline Archive

> **Status**: DEPRECATED (2026-01-27)  
> **Replaced By**: InsideAirbnb snapshot pipeline

---

## What It Was

The Sahibinden pipeline was the original data source for this project, designed to scrape housing sale listings from sahibinden.com (Turkey's largest classifieds platform).

### Original Scope
- **Domain**: Istanbul housing sale listings
- **Method**: Web scraping with polite rate limiting
- **Entity Type**: `housing_sale`
- **Data Fields**: price, area_m2, room_count, district, neighborhood, etc.

### Components

| Component | Path | Purpose |
|-----------|------|---------|
| Scraper | `cmi/ingest/housing/scraper.py` | HTTP-based listing scraper |
| Parser | `cmi/ingest/housing/parser.py` | HTML parsing to extract fields |
| HTTP Client | `cmi/ingest/http.py` | Polite HTTP client with retries |
| Staging Model | `dbt_project/models/staging/stg_raw_events.sql` | Parse JSONB payload |
| Dimension | `dbt_project/models/marts/dim_listings.sql` | Current listing state |
| Fact | `dbt_project/models/marts/fct_listing_snapshots.sql` | Point-in-time snapshots |
| Market Summary | `dbt_project/models/marts/fct_daily_market_summary.sql` | District aggregations |
| Quality Metrics | `dbt_project/models/quality/data_quality_metrics.sql` | Run-level quality scores |
| Reliability | `dbt_project/models/quality/source_reliability.sql` | Source reliability tracking |

---

## Why It Was Deprecated

### 1. HTTP 403 Forbidden Errors

Sahibinden.com began returning 403 Forbidden errors for all scraping attempts:

```
HTTP 403 Forbidden
Access denied - potential bot detection
```

No official API is available, and bypassing anti-bot measures would violate:
- Project ethics guidelines (`.windsurfrules`)
- `docs/DATA_ETHICS_AND_LEGAL.md` principles

### 2. Unsafe Data Type Casts

The Turkish real estate market uses formats like "3+1" for room counts (3 rooms + 1 living room). The original staging model used unsafe casts:

```sql
-- This fails on "3+1" values
(payload->>'room_count')::int as room_count
```

This caused dbt compilation/runtime failures.

### 3. Single-City Limitation

The sahibinden pipeline was limited to Istanbul, making it difficult to demonstrate multi-city data engineering patterns.

---

## What Replaced It

### InsideAirbnb Pipeline

InsideAirbnb (insideairbnb.com) provides:
- **CC0-licensed** public domain data
- **CSV snapshots** (no scraping required)
- **Multiple cities** (100+ worldwide)
- **Regular updates** (~4 snapshots/year/city)
- **Clean numeric data** (no "3+1" issues)

### Architectural Decision

See: `memory_bank/02_ARCHITECTURE_DECISIONS.md` → ADR-020

---

## Disabled Models

The following dbt models have been disabled with `{{ config(enabled=false) }}`:

| Model | Reason |
|-------|--------|
| `stg_raw_events` | Sahibinden-specific, unsafe casts |
| `dim_listings` | Depends on stg_raw_events |
| `fct_listing_snapshots` | Depends on stg_raw_events |
| `fct_daily_market_summary` | Depends on fct_listing_snapshots |
| `data_quality_metrics` | Depends on stg_raw_events |
| `source_reliability` | Depends on data_quality_metrics |

---

## Archived Code (Not Deleted)

The following ingestion code is preserved but not actively used:

```
cmi/ingest/housing/
├── __init__.py
├── parser.py      # HTML parsing logic
└── scraper.py     # Web scraping orchestration

cmi/ingest/http.py  # HTTP client with rate limiting
```

### Why Keep It?

1. **Reference Implementation**: Shows how to build a polite scraper
2. **Learning Material**: Demonstrates HTML parsing patterns
3. **Potential Future Use**: If sahibinden provides an API or access changes

---

## Migration Path

If you need sahibinden-style data:

1. **Use Local Datasets**: `cmi ingest dataset --path <file.json>`
2. **Create Synthetic Data**: Generate test fixtures matching the schema
3. **Wait for API**: Monitor sahibinden for official API availability

---

## Known Issues (Historical)

| Issue | Impact | Status |
|-------|--------|--------|
| 403 Forbidden | Cannot scrape | Blocking |
| "3+1" room format | Cast failures | Design flaw |
| Single city | Limited demo value | Limitation |
| Rate limiting | Slow ingestion | Expected |

---

## References

- ADR-020: InsideAirbnb Pivot Decision
- `docs/DATA_ETHICS_AND_LEGAL.md`: Scraping ethics
- `.windsurfrules`: Project governance
