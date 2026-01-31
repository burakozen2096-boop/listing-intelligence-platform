"""Pytest configuration and shared fixtures."""

import pytest
from click.testing import CliRunner


@pytest.fixture
def cli_runner() -> CliRunner:
    """Provide a Click CLI test runner."""
    return CliRunner()


@pytest.fixture
def sample_payload() -> dict:
    """Provide a sample listing payload for testing."""
    return {
        "listing_id": "TEST-001",
        "title": "Test Listing",
        "price": 1000000,
        "currency": "TRY",
        "area_m2": 100,
        "room_count": 3,
        "district": "Test District",
    }


@pytest.fixture
def sample_listing_html() -> str:
    """Provide sample HTML for parser testing."""
    return """
    <html>
    <head><title>Test Listing</title></head>
    <body>
        <h1 class="classifiedTitle">Test Kadıköy 3+1 Daire</h1>
        <div class="classifiedInfo">
            <span class="price">1.500.000 TL</span>
        </div>
    </body>
    </html>
    """
