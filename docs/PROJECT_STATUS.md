# Project Status

> **Last Updated**: 2026-01-28 (MVP Complete)

## Current Phase

**MVP COMPLETE** ✅

## MVP Definition

**MVP = Phase 0 + Phase 1 + Phase 2**

| Component | Status |
|-----------|--------|
| Phase 0: Infrastructure | ✅ Complete |
| Phase 1: Ingestion + Modeling | ✅ Complete |
| Phase 2: Analysis + Visualization | ✅ Complete |
| Phase 3: Reporting | ⚪ Next (post-MVP) |
| Phase 4: Dataset Expansion | 🅿️ Parked |
| Phase 5: AI | 🅿️ Parked |

## MVP Deliverables

### Data Loaded
- **City**: Amsterdam
- **Snapshots**: 2 (2024-03-11, 2024-06-10)
- **Total Listings**: 18,255 raw events

### dbt Models
- `dbt run`: 5 models, 0 errors
- `dbt test`: 18 tests, 0 failures

### Analysis Artifacts
- **Script**: `scripts/phase2_analysis.py`
- **Report**: `reports/analysis/AMSTERDAM_MVP_REPORT.md`
- **Charts**: 5 visualizations in `reports/analysis/charts/`

## Recent Changes (2026-01-28)

### Phase 2 MVP Execution
- ✅ Added `cmi ingest insideairbnb sync` command
- ✅ Synced 2 full Amsterdam snapshots (18,255 listings)
- ✅ Fixed dbt type casting issues (nullif, numeric→int)
- ✅ Disabled legacy snapshot and tests
- ✅ Generated 5 matplotlib charts
- ✅ Created MVP analysis report

### Previous Sessions
- 2026-01-27: Strategic realignment, analysis planning
- 2026-01-27: Sahibinden disablement, InsideAirbnb models
- 2026-01-26: InsideAirbnb pivot, fixtures

### Known Blockers
- None

### Next Steps (Post-MVP)
1. Add more cities (London, Paris)
2. Build CLI report generation
3. Add data quality dashboards

### PARKED (Do NOT Start)
- Calendar ingestion (Phase 4)
- Reviews ingestion (Phase 4)
- AI insights (Phase 5)

## Phase 0 — COMPLETED ✅

### Documentation
- [x] README.md
- [x] HOW_TO_RUN.md
- [x] docs/PROJECT_RULES.md
- [x] docs/GITHUB_PROTOCOLS.md
- [x] docs/CODING_STANDARDS.md
- [x] docs/TEST_STANDARDS.md
- [x] docs/DATA_ETHICS_AND_LEGAL.md
- [x] docs/PHASES_AND_SLICES.md
- [x] docs/PROJECT_STATUS.md
- [x] docs/TECHNICAL_DEBT.md

### Memory Bank
- [x] memory_bank/00_PROJECT_CONTEXT.md
- [x] memory_bank/01_ARCHITECTURE_OVERVIEW.md
- [x] memory_bank/02_ARCHITECTURE_DECISIONS.md
- [x] memory_bank/03_DATA_MODEL.md
- [x] memory_bank/04_INGESTION_SPECS.md
- [x] memory_bank/05_FILTER_PROFILES.md
- [x] memory_bank/06_TESTING_STRATEGY.md
- [x] memory_bank/07_REPORTING_AND_CHARTS.md
- [x] memory_bank/08_AI_INSIGHT_PLAN.md
- [x] memory_bank/09_BACKLOG_AND_NEXT_IDEAS.md

### Infrastructure
- [x] docker-compose.yml (PostgreSQL)
- [x] .env.example
- [x] .gitignore
- [x] .windsurfrules
- [x] pyproject.toml
- [x] config/filter_profiles.yaml

### Code
- [x] cmi/config.py
- [x] cmi/cli.py
- [x] cmi/db/connect.py
- [x] cmi/db/migrations/
- [x] cmi/utils/hashing.py
- [x] cmi/utils/logging.py
- [x] cmi/ingest/base.py

### Tests
- [x] tests/test_hashing.py
- [x] tests/test_config.py
- [x] tests/conftest.py

## Phase 1 — InsideAirbnb Listings 🟡

### Slice 1.1: InsideAirbnb Ingestion Module ✅
- [x] Created `cmi/ingest/insideairbnb/loader.py`
- [x] CSV loader for listings_summary
- [x] CLI: `cmi ingest insideairbnb load`
- [x] Source files registry integration

### Slice 1.2: InsideAirbnb Fixtures ✅
- [x] `tests/fixtures/insideairbnb/` directory
- [x] Amsterdam fixture (12 sample listings)
- [x] No PII columns

### Slice 1.3: URL Manifest ✅
- [x] Create `config/insideairbnb_manifest.yaml`
- [x] CLI: `cmi ingest insideairbnb detect`
- [x] Tests: `tests/test_manifest.py`

### Slice 1.4: dbt Staging Models ✅
- [x] `stg_insideairbnb_listings` model
- [x] Stub models for calendar, reviews
- [x] Schema tests

### Slice 1.5: City Market Marts ✅
- [x] `fct_city_market_snapshot` (city aggregations)
- [x] `dim_listings_airbnb_scd2` (SCD Type 2)
- [x] `fct_listings_snapshot` (listing snapshots)

## Blockers

None currently.

## Metrics

| Metric | Value |
|--------|-------|
| Active dbt Models | 5 |
| Disabled dbt Models | 6 (legacy) |
| Test Coverage | TBD |

## Recent Activity

### 2026-01-27 (Documentation Hygiene)
- Standardized memory_bank file naming
- Updated 00_PROJECT_CONTEXT.md for InsideAirbnb
- Created 12_RESUME_RUNBOOK.md
- Cleaned up PROJECT_STATUS.md

### 2026-01-27 (Refactor Closure)
- Disabled 6 sahibinden dbt models
- Created dim_listings_airbnb_scd2 (SCD2)
- Created fct_listings_snapshot
- Created docs/legacy/SAHIBINDEN_ARCHIVE.md
- dbt run/test passes

### 2026-01-26 (InsideAirbnb Pivot)
- Fixed payload_hash bug in dataset ingestion
- Added raw.source_files registry table
- Created InsideAirbnb ingestion module
- Added CLI commands for InsideAirbnb
- Created Amsterdam fixtures
- Added ADR-020, ADR-021

### 2026-01-19 (Foundation)
- Phase 0 completed
- Project initialization
- Created governance documentation
- Set up PostgreSQL infrastructure

## Legacy (Archived)

> The following sahibinden-related components are ARCHIVED (disabled, not deleted).
> See `docs/legacy/SAHIBINDEN_ARCHIVE.md` for details.

- `cmi/ingest/housing/` — HTML scraper (403 blocked)
- `stg_raw_events` — Disabled
- `dim_listings` — Disabled
- `fct_listing_snapshots` — Disabled
- `fct_daily_market_summary` — Disabled
- `data_quality_metrics` — Disabled
- `source_reliability` — Disabled

## Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| InsideAirbnb URL changes | Medium | Low | URL manifest, manual verification |
| Schema changes in CSVs | Medium | Low | Flexible parsing, schema tests |
| Data quality issues | Medium | Medium | dbt tests, monitoring |

## Decision Log

See `memory_bank/02_ARCHITECTURE_DECISIONS.md` for detailed architecture decisions.

## Contact

Project maintainer: [Project Owner]
