# Test Standards

## Test Framework
- **Framework**: pytest
- **Coverage**: pytest-cov
- **Minimum Coverage**: 80% for core modules

## Test Layers

### 1. Unit Tests
**Scope**: Individual functions and classes in isolation.

**What to test**:
- Hashing stability (same input → same output)
- Parser field extraction
- Configuration loading
- Utility functions

**Example**:
```python
def test_compute_hash_is_stable():
    payload = "test payload"
    hash1 = compute_hash(payload)
    hash2 = compute_hash(payload)
    assert hash1 == hash2

def test_compute_hash_differs_for_different_input():
    assert compute_hash("a") != compute_hash("b")
```

**Location**: `tests/unit/`

### 2. Contract Tests
**Scope**: Database schema and data contracts.

**What to test**:
- Raw schema tables exist
- Required columns present
- Metadata fields populated per ingestion event
- Foreign key relationships

**Example**:
```python
def test_raw_events_has_required_columns(db_connection):
    columns = get_table_columns(db_connection, "raw.raw_events")
    required = {"id", "run_id", "fetched_at", "source_url", "payload_hash"}
    assert required.issubset(columns)

def test_ingestion_run_creates_metadata(db_connection, sample_run):
    run = get_run(db_connection, sample_run.run_id)
    assert run.fetched_at is not None
    assert run.domain is not None
    assert run.entity_type is not None
```

**Location**: `tests/contract/`

### 3. Integration Tests
**Scope**: Component interactions, database operations.

**What to test**:
- CLI commands execute successfully
- Database migrations apply cleanly
- Ingestion writes to correct tables

**Example**:
```python
def test_init_db_creates_schema(docker_db):
    runner = CliRunner()
    result = runner.invoke(cli, ["init-db"])
    assert result.exit_code == 0
    assert schema_exists(docker_db, "raw")

def test_ingest_demo_creates_events(initialized_db):
    runner = CliRunner()
    result = runner.invoke(cli, ["ingest", "demo"])
    assert result.exit_code == 0
    count = get_event_count(initialized_db)
    assert count == 3
```

**Location**: `tests/integration/`

### 4. E2E Smoke Tests
**Scope**: Full pipeline execution.

**What to test**:
- `cmi ingest --profile small` runs end-to-end
- Row counts match expectations
- Run status is recorded correctly

**Example**:
```python
@pytest.mark.e2e
def test_small_profile_ingestion(live_db):
    runner = CliRunner()
    result = runner.invoke(cli, ["ingest", "--profile", "small"])
    
    assert result.exit_code == 0
    
    runs = list_runs(live_db)
    assert len(runs) >= 1
    
    latest = runs[0]
    assert latest.status == "completed"
    assert latest.event_count > 0
```

**Location**: `tests/e2e/`

### 5. Data Quality Tests
**Scope**: Data integrity and quality assertions.

**What to test**:
- Null rate thresholds
- Duplicate detection
- Run-to-run row delta sanity
- Value range validation

**Example**:
```python
def test_price_null_rate_below_threshold(db_connection):
    null_rate = calculate_null_rate(db_connection, "raw.raw_events", "price")
    assert null_rate < 0.05  # Less than 5% nulls

def test_no_duplicate_payload_hashes_per_run(db_connection):
    duplicates = find_duplicate_hashes(db_connection)
    assert len(duplicates) == 0

def test_row_delta_is_reasonable(db_connection, previous_run, current_run):
    prev_count = get_run_event_count(db_connection, previous_run)
    curr_count = get_run_event_count(db_connection, current_run)
    delta_pct = abs(curr_count - prev_count) / max(prev_count, 1)
    assert delta_pct < 0.5  # Less than 50% change
```

**Location**: `tests/quality/`

## Test Configuration

### pytest.ini
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
markers =
    unit: Unit tests (fast, no external deps)
    contract: Contract tests (requires db schema)
    integration: Integration tests (requires running db)
    e2e: End-to-end tests (full pipeline)
    quality: Data quality tests
addopts = -v --tb=short
```

### conftest.py Structure
```python
import pytest
from cmi.db.connect import get_connection

@pytest.fixture(scope="session")
def docker_db():
    """Spin up test database for session."""
    # Setup test container
    yield connection
    # Teardown

@pytest.fixture(scope="function")
def db_connection(docker_db):
    """Transaction-wrapped connection for test isolation."""
    conn = docker_db
    conn.begin()
    yield conn
    conn.rollback()

@pytest.fixture
def sample_run(db_connection):
    """Create a sample ingestion run."""
    return create_test_run(db_connection)
```

## Running Tests

### All Tests
```bash
pytest
```

### By Layer
```bash
pytest -m unit
pytest -m contract
pytest -m integration
pytest -m e2e
pytest -m quality
```

### With Coverage
```bash
pytest --cov=cmi --cov-report=html
```

### Fast Feedback (unit only)
```bash
pytest -m unit -x --ff
```

## Test Data

### Fixtures Over Factories
Use pytest fixtures for test data, not factory libraries.

### No Real Data
- **NEVER** use real scraped data in tests
- Use synthetic/mock data only
- Keep fixtures minimal and focused

### Sample Data Location
```
tests/
  fixtures/
    sample_listing.html
    sample_response.json
```

## CI Integration

### Test Matrix
```yaml
test:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - name: Unit Tests
      run: pytest -m unit
    - name: Contract Tests
      run: pytest -m contract
    - name: Integration Tests
      run: pytest -m integration
```

### Required Checks
- All unit tests pass
- All contract tests pass
- Coverage >= 80%

## Test Naming Convention

```python
def test_<unit>_<scenario>_<expected_result>():
    pass

# Examples:
def test_compute_hash_with_empty_string_returns_valid_hash():
    pass

def test_parser_with_missing_price_returns_none():
    pass

def test_cli_init_db_with_existing_schema_is_idempotent():
    pass
```
