# Listing Intelligence Platform

> **A production-grade data engineering pipeline for analyzing short-term rental market dynamics**

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg)](https://www.postgresql.org/)
[![dbt](https://img.shields.io/badge/dbt-1.7-orange.svg)](https://www.getdbt.com/)

## What This Project Demonstrates

This portfolio project showcases **end-to-end data engineering skills** using real Airbnb market data:

| Skill | Implementation |
|-------|---------------|
| **Incremental Ingestion** | Append-only raw layer with run_id lineage tracking |
| **Idempotent Pipelines** | Deterministic hashing, safe-to-retry operations |
| **SCD Type 2** | Tracking price/availability changes over time |
| **Snapshot Facts** | Point-in-time market analytics |
| **Data Quality** | dbt tests, sanity checks, outlier exclusion |
| **Reproducible Analytics** | CLI commands, documented methodology |

---

## MVP Scope

- **City:** Amsterdam (3 quarterly snapshots)
- **Datasets:** listings_summary (~16 cols) + listings_detailed (~75 cols)
- **Time Span:** December 2023 - June 2024
- **Total Listings Analyzed:** ~27,000 across all snapshots

---

## Key Insights (10 Analyses)

### 01. Market Overview
![Market Overview](reports/analysis/charts/01_summary_market_overview.png)

- **+6.5% listing growth** (8.7k → 9.3k) over 6 months
- **+17.5% median price increase** (€200 → €235/night)
- 8,000+ unique hosts with ~80% entire homes

### 02. Churn & Retention
![Churn](reports/analysis/charts/02_summary_churn_retention.png)

- **~90% retention rate** between snapshots
- Market shows high stability with moderate turnover

### 03. Price Distribution
![Price Distribution](reports/analysis/charts/03_summary_price_distribution.png)

- Majority clustered €100-€300/night (IQR-filtered)
- Clear price segmentation by room type

### 06. Availability Tiers
![Availability](reports/analysis/charts/06_detailed_availability_tiers.png)

- 40%+ listings "always available" (271-365 days)
- Suggests significant professional hosting presence

### 09. Host Professionalization
![Host Prof](reports/analysis/charts/09_detailed_host_professionalization.png)

- Mix of casual (single-listing) and professional hosts
- ~5% of hosts manage 6+ listings

📊 **[View Full Report with All 10 Analyses](reports/analysis/AMSTERDAM_MVP_REPORT.md)**

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    DATA FLOW                                  │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  InsideAirbnb CSV  →  raw.raw_events  →  staging  →  marts  │
│       ↓                    ↓                ↓          ↓     │
│  (listings.csv)      (append-only)    (typed)    (SCD2/fact)│
│                           ↓                                  │
│                    raw.source_files                          │
│                    raw.ingestion_runs                        │
│                    (full lineage)                            │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**Key Tables:**
- `raw.raw_events` - Immutable event store with JSON payloads
- `raw.source_files` - Registry of ingested snapshot files  
- `raw.ingestion_runs` - Run metadata with status/counts
- `staging.stg_insideairbnb_listings_summary` - Typed summary data
- `staging.stg_insideairbnb_listings_detailed` - Full detailed data
- `marts.fct_city_market_snapshot` - City-level aggregations
- `marts.dim_listings_airbnb_scd2` - SCD Type 2 dimension

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11 |
| Package Manager | uv |
| Database | PostgreSQL 16 (Docker) |
| Transformations | dbt-postgres 1.7 |
| Testing | pytest |
| Visualization | matplotlib |

---

## Quick Start (Windows CMD)

**⚠️ Use CMD.exe, not PowerShell** (PowerShell has reliability issues with this project)

```cmd
REM 1. Clone and setup
git clone <repo-url>
cd listing-intelligence-platform

REM 2. Create virtual environment
uv venv
call .venv\Scripts\activate.bat
set PYTHONIOENCODING=utf-8

REM 3. Install dependencies
uv pip install -e ".[dev]"

REM 4. Start PostgreSQL (Docker required)
docker-compose up -d

REM 5. Initialize database schema
.venv\Scripts\cmi.exe init-db

REM 6. Detect available InsideAirbnb snapshots
.venv\Scripts\cmi.exe ingest insideairbnb detect --city amsterdam

REM 7. Sync snapshots (downloads and loads CSV)
.venv\Scripts\cmi.exe ingest insideairbnb sync --city amsterdam --snapshot 2024-06-10

REM 8. Run dbt transformations
cd dbt_project
..\.venv\Scripts\dbt.exe run
..\.venv\Scripts\dbt.exe test
cd ..

REM 9. Run analysis (generates 10 charts + report)
.venv\Scripts\python.exe scripts\mvp_analysis.py
```

### Verification Commands

```cmd
REM Check CLI is working
.venv\Scripts\cmi.exe --help

REM Check database connection
.venv\Scripts\cmi.exe status

REM View ingestion runs
.venv\Scripts\cmi.exe query runs
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `cmi init-db` | Initialize database schema |
| `cmi status` | Show system status |
| `cmi ingest insideairbnb detect` | Detect available snapshots |
| `cmi ingest insideairbnb sync --city <city> --snapshot <date>` | Download and load snapshot |
| `cmi query runs` | List ingestion runs |

---

## Documentation

| Document | Purpose |
|----------|---------|
| [How to Run](docs/HOW_TO_RUN.md) | One-touch setup guide |
| [Project Rules](docs/PROJECT_RULES.md) | Governance & constraints |
| [Phases & Slices](docs/PHASES_AND_SLICES.md) | Delivery roadmap |
| [Data Ethics](docs/DATA_ETHICS_AND_LEGAL.md) | Legal compliance |
| [Query Performance](docs/query_performance.md) | Performance tuning (Phase X) |

---

## Roadmap: Phase X — Performance & Scale

Post-MVP improvements documented in [`docs/query_performance.md`](docs/query_performance.md):

| Optimization | Expected Impact |
|--------------|----------------|
| Indexes on `raw.raw_events` | 10-50x query speedup |
| Materialize staging as tables | Faster downstream joins |
| Incremental fact loading | Reduced refresh time |
| PostgreSQL tuning | Better Docker performance |

## Git Hygiene

- **Raw data is NOT committed** - `data/` is gitignored
- Only analysis outputs (charts, reports) are versioned
- Reproducible from public InsideAirbnb downloads

---

## License & Data Sources

**Code:** MIT License

**Data:** [InsideAirbnb](http://insideairbnb.com/) CC0 public domain snapshots.
No scraping performed. No PII stored.

---

*Built as a portfolio project demonstrating production data engineering practices.*
