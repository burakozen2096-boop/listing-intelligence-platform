# Sahibinden Reference Scan Report

**Generated:** 2026-01-31  
**Purpose:** Identify all Sahibinden-related code/docs for MVP cleanup

---

## Summary

| Category | Files | Status |
|----------|-------|--------|
| Legacy Code (cmi/ingest/housing/) | 3 | ARCHIVE - Not used in MVP |
| Legacy Docs (docs/legacy/) | 1 | OK - Expected location |
| Config Files | 1 | CLEAN - Remove Sahibinden profiles |
| Memory Bank | 6 | CLEAN - Update for InsideAirbnb only |
| dbt Models | 6 | OK - Disabled or generic |
| Other Docs | 8 | REVIEW - Update context |

**Total References:** 105 across 34 files

---

## Files by Category

### 1. Legacy Code (ARCHIVE - Do Not Use)

These files contain Sahibinden scraping code that is **NOT USED** in the MVP:

| File | References | Action |
|------|------------|--------|
| `cmi/ingest/housing/scraper.py` | 7 | Archive only |
| `cmi/ingest/housing/parser.py` | 4 | Archive only |
| `cmi/ingest/housing/__init__.py` | 1 | Archive only |

**Note:** Per `.windsurfrules`, Sahibinden code should only exist in `docs/legacy/`. 
The `cmi/ingest/housing/` folder exists but is NOT actively used. 
Consider moving to `docs/legacy/code/` in a future cleanup.

### 2. Legacy Documentation (OK)

| File | References | Status |
|------|------------|--------|
| `docs/legacy/SAHIBINDEN_ARCHIVE.md` | 8 | OK - Expected |

### 3. Config Files (NEEDS CLEANUP)

| File | References | Action |
|------|------------|--------|
| `config/filter_profiles.yaml` | 7 | Remove Sahibinden profiles |

### 4. Memory Bank (NEEDS CLEANUP)

| File | References | Action |
|------|------------|--------|
| `memory_bank/00_PROJECT_CONTEXT.md` | 3 | Update context |
| `memory_bank/02_ARCHITECTURE_DECISIONS.md` | 3 | Historical OK |
| `memory_bank/03_DATA_MODEL.md` | 4 | Update for InsideAirbnb |
| `memory_bank/04_INGESTION_SPECS.md` | 5 | Update for InsideAirbnb |
| `memory_bank/05_FILTER_PROFILES.md` | 7 | Remove Sahibinden profiles |
| `memory_bank/09_BACKLOG_AND_NEXT_IDEAS.md` | 4 | Mark as legacy |
| `memory_bank/10_REFACTOR_STEPS.md` | 6 | Historical OK |
| `memory_bank/11_REFACTOR_LOG.md` | 4 | Historical OK |

### 5. dbt Models (OK - Disabled/Generic)

| File | References | Status |
|------|------------|--------|
| `dbt_project/models/staging/stg_raw_events.sql` | 3 | Generic model |
| `dbt_project/models/marts/dim_listings.sql` | 2 | Disabled |
| `dbt_project/models/marts/fct_daily_market_summary.sql` | 2 | Disabled |
| `dbt_project/models/marts/fct_listing_snapshots.sql` | 2 | Disabled |
| `dbt_project/models/quality/data_quality_metrics.sql` | 2 | Generic |
| `dbt_project/models/quality/source_reliability.sql` | 2 | Generic |
| `dbt_project/snapshots/snap_listings.sql` | 1 | Disabled |

### 6. Other Documentation (REVIEW)

| File | References | Action |
|------|------------|--------|
| `docs/PHASES_AND_SLICES.md` | 10 | Update roadmap |
| `docs/PROJECT_STATUS.md` | 5 | Update status |
| `docs/CODING_STANDARDS.md` | 2 | Generic examples |
| `docs/PROJECT_RULES.md` | 1 | Governance OK |
| `docs/GITHUB_PROTOCOLS.md` | 1 | Generic |
| `docs/TEST_PLAN.md` | 1 | Update scope |

### 7. Other Code (Minor)

| File | References | Status |
|------|------------|--------|
| `cmi/cli.py` | 1 | Housing command group |
| `cmi/ingest/base.py` | 1 | Base class |
| `cmi/experiments/randomizer.py` | 1 | Experiment code |
| `tests/test_profiles.py` | 1 | Test file |

---

## Recommended Cleanup Actions

### For MVP Commit (Do Now)

1. **Remove Sahibinden profiles from config:**
   - Edit `config/filter_profiles.yaml` - keep only InsideAirbnb
   
2. **Update memory_bank/05_FILTER_PROFILES.md:**
   - Remove Sahibinden profile documentation
   - Keep only InsideAirbnb profiles

### Post-MVP (Future)

1. Move `cmi/ingest/housing/` to `docs/legacy/code/`
2. Update memory_bank docs to remove Sahibinden context
3. Update `docs/PHASES_AND_SLICES.md` to clarify InsideAirbnb focus
4. Clean up disabled dbt models

---

## Files Safe to Ignore

These files contain Sahibinden references but are:
- Historical documentation (memory_bank refactor logs)
- Disabled dbt models
- Legacy archive documentation

No action required for MVP.

---

*This report was generated to track Sahibinden references for the MVP cleanup.*
