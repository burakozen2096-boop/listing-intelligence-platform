# Test Plan - Listing Intelligence Platform

> **Last Updated**: 2026-01-19

This document defines the testing strategy for validating data pipelines before production use or AI integration.

---

## Test Tiers

### Tier 1: Smoke Tests (No Network)

**Purpose**: Verify basic infrastructure works without external dependencies.

| Test | Command | Expected |
|------|---------|----------|
| CLI loads | `cmi --help` | Shows help without errors |
| DB connection | `cmi init-db` | Schema created successfully |
| Demo ingestion | `cmi ingest demo` | 3 events inserted |
| Dataset ingestion | `cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 5` | 5 events inserted |
| dbt run | `cd dbt_project && dbt run` | All models succeed |
| dbt test | `cd dbt_project && dbt test` | All tests pass |
| Query works | `cmi query runs` | Shows run history |

**Run frequency**: Every code change, CI pipeline.

### Tier 2: Dataset Ingestion Tests

**Purpose**: Validate pipeline with realistic data volume.

| Profile | Records | Command |
|---------|---------|---------|
| Minimal | 5 | `cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 5` |
| Small | 10 | `cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 10` |
| Full sample | 20 | `cmi ingest dataset --path tests/fixtures/housing_sample.json` |

**Validation checks**:
- `cmi query runs` shows completed status
- `cmi quality report` shows passing quality score
- dbt models rebuild successfully

### Tier 3: Randomized Experiment Tests

**Purpose**: Test pipeline stability with varied parameters.

```bash
# Run 3 experiments with different seeds
cmi experiments run --mode dataset --seed 42 --limit 10
cmi experiments run --mode dataset --seed 123 --limit 15
cmi experiments run --mode dataset --seed 999 --limit 20

# Compare runs
cmi experiments list
cmi experiments reports
```

**Expected**:
- All experiments complete
- Markdown reports generated in `reports/experiments/`
- Quality scores remain stable (>70)

### Tier 4: Live Scraping Tests (EXPERIMENTAL)

**Purpose**: Test real data ingestion (may fail due to 403).

> ⚠️ **WARNING**: Live scraping may return 403 Forbidden. Excluded from baseline tests.

```bash
# Dry run first
cmi ingest housing --profile small --dry-run

# Attempt live (may fail)
cmi ingest housing --profile small
```

**If 403**:
- This is expected behavior
- Use dataset ingestion instead
- Document any successful runs for future reference

---

## Data Size Guidance

| Use Case | Recommended Size | Command |
|----------|------------------|---------|
| Unit tests | 3 (demo) | `cmi ingest demo` |
| Smoke tests | 5-10 | `cmi ingest dataset ... --limit 10` |
| Development | 20-50 | `cmi ingest dataset ...` (full sample) |
| Analysis | 100-500 | Use larger dataset file |
| Production | 1000+ | Requires permitted data source |

---

## Quality Thresholds

| Metric | Minimum | Target |
|--------|---------|--------|
| Quality Score | 70 | 85+ |
| Null Rate (Price) | <20% | <5% |
| Null Rate (Area) | <30% | <10% |
| Uniqueness Rate | 95% | 99% |

---

## Regression Testing Workflow

### Before Code Changes

```bash
# Baseline run
cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 10
cmi quality report > baseline_quality.txt
```

### After Code Changes

```bash
# Regression run
cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 10
cmi quality report > new_quality.txt

# Compare
cmi experiments diff <baseline_run_id> <new_run_id>
```

---

## CI/CD Integration

### Recommended CI Steps

```yaml
steps:
  - name: Setup
    run: |
      uv venv
      source .venv/bin/activate
      uv pip install -e ".[dev]"

  - name: Start DB
    run: docker-compose up -d

  - name: Init DB
    run: cmi init-db

  - name: Smoke Test
    run: |
      cmi ingest demo
      cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 5

  - name: dbt Tests
    run: |
      cd dbt_project
      dbt run
      dbt test

  - name: Unit Tests
    run: pytest -v

  - name: Cleanup
    run: docker-compose down
```

---

## Test Data Files

| File | Records | Description |
|------|---------|-------------|
| `tests/fixtures/housing_sample.json` | 20 | Sample Istanbul housing listings |
| `tests/fixtures/sample_listing_detail.html` | 1 | HTML fixture for parser tests |
| `tests/fixtures/expected_parsed_listing.json` | 1 | Expected parser output |

---

## Known Test Limitations

1. **No live scraping in baseline**: Sahibinden returns 403
2. **Mock LLM only**: AI reports use placeholder text
3. **Single-node only**: No distributed testing
4. **Limited sample size**: 20 records in sample file

---

## Adding New Test Data

To add more test records:

1. Add entries to `tests/fixtures/housing_sample.json`
2. Follow the existing schema (see `expected_parsed_listing.json`)
3. Use synthetic/anonymized data only
4. Do NOT commit real scraped data
