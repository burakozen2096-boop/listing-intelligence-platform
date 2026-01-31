# Coding Standards

## Python Version
- **Required**: Python 3.11+
- **Type Hints**: Mandatory for all function signatures

## Code Style

### Formatting
- **Formatter**: ruff format
- **Line Length**: 100 characters max
- **Indentation**: 4 spaces (no tabs)

### Linting
- **Linter**: ruff
- **Config**: `pyproject.toml`

```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "C4", "SIM"]
ignore = ["E501"]  # Line length handled by formatter
```

## Naming Conventions

### Variables & Functions
```python
# snake_case for variables and functions
run_id = generate_run_id()
payload_hash = compute_hash(data)

def fetch_listings(filter_profile: str) -> list[dict]:
    pass
```

### Classes
```python
# PascalCase for classes
class HousingParser:
    pass

class IngestionRun:
    pass
```

### Constants
```python
# UPPER_SNAKE_CASE for constants
DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3
```

### Private Members
```python
# Single underscore prefix for internal use
def _parse_price(raw: str) -> int:
    pass

class Parser:
    def __init__(self):
        self._cache = {}
```

## Module Structure

### Standard Order
```python
"""Module docstring."""

# 1. Future imports (if needed)
from __future__ import annotations

# 2. Standard library imports
import hashlib
import logging
from datetime import datetime
from pathlib import Path

# 3. Third-party imports
import httpx
from pydantic import BaseModel

# 4. Local imports
from cmi.config import settings
from cmi.utils.hashing import compute_hash

# 5. Constants
DEFAULT_TIMEOUT = 30

# 6. Module-level logger
logger = logging.getLogger(__name__)

# 7. Classes and functions
class MyClass:
    pass

def my_function():
    pass
```

## Type Hints

### Required Everywhere
```python
def fetch_page(url: str, timeout: int = 30) -> httpx.Response:
    pass

def parse_listings(html: str) -> list[dict[str, Any]]:
    pass

def get_run(run_id: str) -> IngestionRun | None:
    pass
```

### Use Modern Syntax
```python
# Good (Python 3.11+)
def process(items: list[str]) -> dict[str, int]:
    pass

# Avoid (old style)
from typing import List, Dict
def process(items: List[str]) -> Dict[str, int]:
    pass
```

## Docstrings

### Google Style
```python
def compute_hash(payload: str, algorithm: str = "sha256") -> str:
    """Compute cryptographic hash of payload.

    Args:
        payload: The string content to hash.
        algorithm: Hash algorithm to use. Defaults to "sha256".

    Returns:
        Hexadecimal digest of the hash.

    Raises:
        ValueError: If algorithm is not supported.

    Example:
        >>> compute_hash("hello")
        '2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824'
    """
    pass
```

### Class Docstrings
```python
class HousingParser:
    """Parser for sahibinden.com housing listings.

    Extracts structured data from listing HTML pages.
    Handles price, location, and attribute parsing.

    Attributes:
        domain: Source domain identifier.
        entity_type: Type of entity being parsed.
    """
    pass
```

## Error Handling

### Specific Exceptions
```python
# Define custom exceptions
class IngestionError(Exception):
    """Base exception for ingestion errors."""
    pass

class ParseError(IngestionError):
    """Failed to parse listing data."""
    pass

class RateLimitError(IngestionError):
    """Rate limit exceeded."""
    pass
```

### Explicit Handling
```python
try:
    response = fetch_page(url)
except httpx.TimeoutException:
    logger.warning(f"Timeout fetching {url}")
    raise RateLimitError("Request timed out") from None
except httpx.HTTPError as e:
    logger.error(f"HTTP error: {e}")
    raise IngestionError(f"Failed to fetch: {e}") from e
```

## Logging

### Standard Pattern
```python
import logging

logger = logging.getLogger(__name__)

def process_listing(listing_id: str) -> None:
    logger.debug(f"Processing listing {listing_id}")
    
    try:
        result = parse(listing_id)
        logger.info(f"Parsed listing {listing_id}: {result.title}")
    except ParseError as e:
        logger.warning(f"Parse failed for {listing_id}: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error for {listing_id}")
        raise
```

### Log Levels
- `DEBUG`: Detailed diagnostic info
- `INFO`: Confirmation of expected behavior
- `WARNING`: Something unexpected but recoverable
- `ERROR`: Serious problem, function failed
- `CRITICAL`: System-wide failure

## Testing

### Test File Naming
```
tests/
  test_hashing.py      # Unit tests for hashing module
  test_parser.py       # Unit tests for parser
  test_cli.py          # CLI integration tests
  conftest.py          # Shared fixtures
```

### Test Function Naming
```python
def test_compute_hash_returns_consistent_value():
    pass

def test_compute_hash_raises_on_invalid_algorithm():
    pass

def test_parser_extracts_price_from_listing():
    pass
```

### Fixtures
```python
import pytest

@pytest.fixture
def sample_listing_html() -> str:
    return "<html>...</html>"

@pytest.fixture
def db_connection(tmp_path):
    # Setup
    conn = create_test_db(tmp_path)
    yield conn
    # Teardown
    conn.close()
```

## Configuration

### Use Pydantic Settings
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://localhost/cmi"
    log_level: str = "INFO"
    request_timeout: int = 30
    
    class Config:
        env_file = ".env"
        env_prefix = "CMI_"
```

## Database

### SQL Style
```sql
-- Use UPPER CASE for SQL keywords
SELECT
    id,
    listing_id,
    fetched_at
FROM raw.raw_events
WHERE domain = 'sahibinden'
ORDER BY fetched_at DESC
LIMIT 100;
```

### Parameterized Queries
```python
# Good - parameterized
cursor.execute(
    "SELECT * FROM raw.raw_events WHERE run_id = %s",
    (run_id,)
)

# Bad - string formatting (SQL injection risk)
cursor.execute(f"SELECT * FROM raw.raw_events WHERE run_id = '{run_id}'")
```
