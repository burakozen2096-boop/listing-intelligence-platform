# Phases and Slices

## Planning Model

- **Phases** = Large milestones with clear objectives
- **Slices** = 1-2 prompt vertical deliveries within a phase

Each slice delivers working, tested functionality end-to-end.

---

## PHASE 0 — Foundation & Infrastructure

**Objective**: Establish project foundation, governance, infrastructure, and fix ingestion contracts.

### Slice 0.1: Project Structure ✅
- [x] Create repository structure
- [x] Generate `.windsurfrules`
- [x] Create `docs/` governance files
- [x] Create `memory_bank/` documentation

### Slice 0.2: Infrastructure ✅
- [x] Docker Compose for PostgreSQL
- [x] Database connection module
- [x] SQL migrations (raw schema)
- [x] Environment configuration

### Slice 0.3: CLI Foundation ✅
- [x] CLI entry point with Click
- [x] `cmi init-db` command
- [x] `cmi ingest demo` command
- [x] `cmi list-runs` command

### Slice 0.4: Core Utilities ✅
- [x] Hashing utility
- [x] Logging configuration
- [x] Unit tests for utilities

### Slice 0.5: Ingestion Contract Fix ✅
- [x] Fix payload_hash parameter mismatch in dataset ingestion
- [x] Verify dataset ingestion produces >0 events
- [x] Add source_files registry table (migration 004)

### Slice 0.6: Sahibinden Deprecation ✅ (2026-01-27)
- [x] Disable all sahibinden-specific dbt models
- [x] Create docs/legacy/SAHIBINDEN_ARCHIVE.md
- [x] Preserve code for reference, not execution

**Deliverables**:
- Working `cmi` CLI
- PostgreSQL with raw schema + source_files registry
- Demo and dataset ingestion both functional
- Passing test suite
- Sahibinden pipeline archived, not executed

---

## PHASE 1 — InsideAirbnb Listings Snapshot ✅

**Objective**: Ingest InsideAirbnb listings.csv snapshots for 5 EU cities with SCD2 tracking.

> **Note**: Sahibinden scraping is DEPRECATED due to 403 blocking.
> See ADR-020 for pivot decision and docs/legacy/SAHIBINDEN_ARCHIVE.md.

### Slice 1.1: InsideAirbnb Ingestion Module ✅
- [x] Create `cmi/ingest/insideairbnb/` module
- [x] Implement CSV loader for listings_summary
- [x] CLI: `cmi ingest insideairbnb load --city --snapshot --path`
- [x] Register loaded files in raw.source_files

### Slice 1.2: InsideAirbnb Fixtures ✅
- [x] Create `tests/fixtures/insideairbnb/` directory
- [x] Add listings_summary_amsterdam_2024-09-14.csv (12 rows)
- [x] Ensure no PII columns (host_name excluded)

### Slice 1.3: URL Manifest (Snapshot Detection) ✅
- [x] Create `config/insideairbnb_manifest.yaml`
- [x] CLI: `cmi ingest insideairbnb detect` (compares manifest to registry)
- [x] Tests: `tests/test_manifest.py`

### Slice 1.4: dbt Staging Models ✅
- [x] Add source definition for insideairbnb in sources.yml
- [x] Create `stg_insideairbnb_listings` model
- [x] Create stub models: stg_insideairbnb_calendar, stg_insideairbnb_reviews
- [x] Add schema tests (not_null, unique)

### Slice 1.5: City Market Marts ✅
- [x] Create `fct_city_market_snapshot` (city + snapshot_date grain)
- [x] Create `dim_listings_airbnb_scd2` with SCD2 tracking
- [x] Create `fct_listings_snapshot` (listing + city + snapshot grain)
- [x] Verify dbt run/test passes on fixtures

**Deliverables**:
- InsideAirbnb listings ingestion (5 cities)
- Snapshot registry (raw.source_files)
- dbt staging + marts for listings
- SCD2 dimension tracking
- CI-safe fixtures

**MVP Cities**: London, Barcelona, Paris, Amsterdam, Rome

**Status**: ✅ COMPLETE

---

## PHASE 2 — Data Analysis & Visualization (MVP CORE) 🟡

**Objective**: Analyze and visualize the modeled data to demonstrate value.

> **Rationale**: MVP must clearly demonstrate data transformation skill.
> Analysis + visualization prove the value of the modeled data.
> This phase is PART OF THE MVP, not optional.

### Slice 2.1: Data Profiling ⚪
- [ ] Profile listings count per city
- [ ] Analyze price distributions
- [ ] Examine availability proxies
- [ ] Identify outliers and missingness
- [ ] Document in `docs/analysis/PHASE_2_DATA_PROFILING.md`

### Slice 2.2: Analysis Design ⚪
- [ ] Define metrics with justification
- [ ] Choose aggregation grains
- [ ] Create `docs/analysis/PHASE_2_ANALYSIS_PLAN.md`

### Slice 2.3: SQL Analyses ⚪
- [ ] Cross-city price comparison
- [ ] Market concentration metrics
- [ ] Price distribution by room type
- [ ] Availability patterns

### Slice 2.4: Visualization ⚪
- [ ] matplotlib/seaborn charts
- [ ] Save to `reports/charts/`
- [ ] Create `docs/analysis/PHASE_2_VISUALS.md`
- [ ] Generate `reports/analysis/*.md`

**Deliverables**:
- Data profiling document
- Analysis plan with justifications
- SQL-based analyses
- Reproducible charts
- Narrative reports

**Status**: 🟡 IN PROGRESS

---

## PHASE 3 — Analytical Reporting (Deterministic Insights) ⚪

**Objective**: Generate deterministic, non-AI narrative insights from analysis.

### Slice 3.1: CLI Reports
- [ ] `cmi report city-summary --city amsterdam`
- [ ] `cmi report market-comparison`
- [ ] Markdown output with embedded metrics

### Slice 3.2: Automated Report Pipeline
- [ ] Generate reports after dbt run
- [ ] Archive reports by date

**Deliverables**:
- CLI report commands
- Automated report generation
- Narrative insights (no AI)

**Status**: ⚪ NEXT (after Phase 2)

---

## PHASE 4 — Dataset Expansion (PARKED) 🅿️

**Objective**: Expand data coverage with calendar and reviews datasets.

> **Status**: PARKED — Scale feature, not MVP blocker.
> Resume after MVP is complete and demonstrated.

### Slice 4.1: Calendar Ingestion (Parked)
- [ ] Extend loader for calendar.csv.gz
- [ ] Handle gzip decompression
- [ ] Grain: city + snapshot_date + listing_id + stay_date

### Slice 4.2: Reviews Ingestion (Parked)
- [ ] Extend loader for reviews.csv
- [ ] Deduplication by review_id

### Slice 4.3: Occupancy & Review Metrics (Parked)
- [ ] `fct_listing_occupancy`
- [ ] `fct_city_review_trend`

**Status**: 🅿️ PARKED

---

## PHASE 5 — AI Insight Layer (PARKED) 🅿️

**Objective**: AI-powered analysis reading ONLY curated metrics (no raw data).

> **Status**: PARKED — Advanced feature, not MVP blocker.
> Resume after deterministic insights are proven.

### Slice 5.1: LLM Integration (Parked)
- [ ] Ollama local LLM support
- [ ] OpenAI API support (optional)

### Slice 5.2: Agent Guardrails (Parked)
- [ ] Verify agent reads only marts/metrics schemas
- [ ] Log all agent queries

**Status**: 🅿️ PARKED

---

## LEGACY — Sahibinden (Archived)

> **Status**: DEPRECATED (2026-01-26)  
> **Reason**: Site returns 403 Forbidden, no official API available.

The following components remain in the codebase but are not actively maintained:

- `cmi/ingest/housing/` - Sahibinden HTML scraper
- `cmi/ingest/http.py` - Polite HTTP client
- Filter profiles for sahibinden domains

These may be reactivated if site access changes or an official API becomes available.

---

## Progress Tracking

| Phase | Status | Start Date | End Date |
|-------|--------|------------|----------|
| Phase 0 | 🟢 Complete | 2026-01-19 | 2026-01-26 |
| Phase 1 (Listings Ingestion) | � Complete | 2026-01-26 | 2026-01-27 |
| Phase 2 (Analysis & Viz) | 🟡 In Progress | 2026-01-27 | - |
| Phase 3 (Reporting) | ⚪ Next | - | - |
| Phase 4 (Dataset Expansion) | 🅿️ Parked | - | - |
| Phase 5 (AI) | 🅿️ Parked | - | - |
| Legacy (Sahibinden) | 🔴 Deprecated | 2026-01-19 | 2026-01-26 |

### Legend
- 🟢 Complete
- 🟡 In Progress
- ⚪ Next
- 🅿️ Parked
- 🔴 Deprecated

---

## MVP Definition

**MVP = Phase 0 + Phase 1 + Phase 2**

| Component | Status |
|-----------|--------|
| Infrastructure | ✅ Complete |
| Ingestion | ✅ Complete |
| dbt Models | ✅ Complete |
| Data Profiling | ⚪ In Progress |
| Analysis | ⚪ Pending |
| Visualization | ⚪ Pending |

**MVP Goal**: Demonstrate data engineering competency through:
1. Clean data pipeline architecture
2. Proper change tracking (SCD2)
3. Thoughtful data analysis
4. Professional documentation
