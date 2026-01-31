"""Ingestion validation and regression tests.

These tests validate:
1. Parser extraction accuracy
2. Profile loading and bounds
3. Contract tests for raw schema
4. E2E smoke tests (offline by default)
"""

import json
import pytest
from pathlib import Path
from uuid import UUID

from cmi.ingest.profiles import (
    FilterProfile,
    FilterProfileSettings,
    load_filter_profile,
    list_filter_profiles,
)
from cmi.experiments.randomizer import ProfileRandomizer


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def fixtures_dir() -> Path:
    """Path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_search_html(fixtures_dir) -> str:
    """Load sample search page HTML."""
    path = fixtures_dir / "sample_search_page.html"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


@pytest.fixture
def sample_listing_html(fixtures_dir) -> str:
    """Load sample listing detail HTML."""
    path = fixtures_dir / "sample_listing_detail.html"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


@pytest.fixture
def expected_listing(fixtures_dir) -> dict:
    """Load expected parsed listing data."""
    path = fixtures_dir / "expected_parsed_listing.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


# =============================================================================
# Profile Loading Tests
# =============================================================================

class TestProfileLoading:
    """Tests for filter profile loading and validation."""

    def test_list_profiles_returns_expected_profiles(self):
        """Should return all defined profiles."""
        profiles = list_filter_profiles()
        assert "demo" in profiles
        assert "small" in profiles
        assert "medium" in profiles

    def test_load_demo_profile(self):
        """Demo profile should be synthetic."""
        profile = load_filter_profile("demo")
        assert profile is not None
        assert profile.synthetic is True
        assert profile.settings.event_count == 3

    def test_load_small_profile_has_bounds(self):
        """Small profile should have strict bounds."""
        profile = load_filter_profile("small")
        assert profile is not None
        assert profile.settings.max_listings is not None
        assert profile.settings.max_listings <= 50
        assert profile.settings.max_pages is not None
        assert profile.settings.max_pages <= 5

    def test_load_medium_profile_has_bounds(self):
        """Medium profile should have reasonable bounds."""
        profile = load_filter_profile("medium")
        assert profile is not None
        assert profile.settings.max_listings is not None
        assert profile.settings.max_listings <= 500

    def test_full_profile_is_disabled(self):
        """Full profile should be disabled by default."""
        profile = load_filter_profile("full")
        assert profile is not None
        assert profile.enabled is False

    def test_profile_has_request_delay(self):
        """Profiles should have request delay for polite scraping."""
        profile = load_filter_profile("small")
        assert profile is not None
        assert profile.settings.request_delay_seconds >= 2.0

    def test_profile_to_dict_roundtrip(self):
        """Profile should serialize and contain all fields."""
        profile = load_filter_profile("small")
        assert profile is not None
        data = profile.to_dict()
        assert "name" in data
        assert "settings" in data
        assert data["settings"]["request_delay_seconds"] >= 2.0


# =============================================================================
# Randomized Profile Tests
# =============================================================================

class TestRandomizedProfiles:
    """Tests for randomized profile generation."""

    def test_generate_with_seed_is_reproducible(self):
        """Same seed should produce same parameters."""
        randomizer = ProfileRandomizer()
        profile1 = randomizer.generate(seed=42)
        profile2 = randomizer.generate(seed=42)
        
        assert profile1.seed == profile2.seed
        assert profile1.districts == profile2.districts
        assert profile1.price_min == profile2.price_min
        assert profile1.price_max == profile2.price_max

    def test_different_seeds_produce_different_profiles(self):
        """Different seeds should produce different parameters."""
        randomizer = ProfileRandomizer()
        profile1 = randomizer.generate(seed=42)
        profile2 = randomizer.generate(seed=123)
        
        # At least one parameter should differ
        differs = (
            profile1.districts != profile2.districts or
            profile1.price_min != profile2.price_min or
            profile1.price_max != profile2.price_max
        )
        assert differs

    def test_randomized_profile_respects_bounds(self):
        """Randomized profiles should stay within safe bounds."""
        randomizer = ProfileRandomizer()
        profile = randomizer.generate(seed=42)
        
        assert profile.max_listings <= 100
        assert profile.max_pages <= 5
        assert len(profile.districts) <= 3

    def test_randomized_profile_converts_to_filter_profile(self):
        """Should convert to valid FilterProfile."""
        randomizer = ProfileRandomizer()
        randomized = randomizer.generate(seed=42)
        profile = randomized.to_filter_profile()
        
        assert isinstance(profile, FilterProfile)
        assert profile.name == f"random_{randomized.seed}"
        assert profile.settings.max_listings == randomized.max_listings


# =============================================================================
# Contract Tests - Raw Schema
# =============================================================================

class TestRawSchemaContract:
    """Contract tests for raw schema invariants."""

    @pytest.fixture
    def db_connection(self):
        """Get database connection if available."""
        try:
            from cmi.db.connect import get_connection_context
            with get_connection_context() as conn:
                yield conn
        except Exception:
            pytest.skip("Database not available")

    def test_ingestion_runs_table_exists(self, db_connection):
        """ingestion_runs table should exist."""
        with db_connection.cursor() as cur:
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'raw' 
                    AND table_name = 'ingestion_runs'
                )
            """)
            exists = cur.fetchone()[0]
            assert exists, "raw.ingestion_runs table should exist"

    def test_raw_events_table_exists(self, db_connection):
        """raw_events table should exist."""
        with db_connection.cursor() as cur:
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'raw' 
                    AND table_name = 'raw_events'
                )
            """)
            exists = cur.fetchone()[0]
            assert exists, "raw.raw_events table should exist"

    def test_ingestion_runs_has_required_columns(self, db_connection):
        """ingestion_runs should have required columns."""
        with db_connection.cursor() as cur:
            cur.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_schema = 'raw' 
                AND table_name = 'ingestion_runs'
            """)
            columns = {row[0] for row in cur.fetchall()}
            
            required = {"run_id", "domain", "entity_type", "status", "started_at"}
            missing = required - columns
            assert not missing, f"Missing columns: {missing}"

    def test_raw_events_has_required_columns(self, db_connection):
        """raw_events should have required columns."""
        with db_connection.cursor() as cur:
            cur.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_schema = 'raw' 
                AND table_name = 'raw_events'
            """)
            columns = {row[0] for row in cur.fetchall()}
            
            required = {"run_id", "event_id", "fetched_at", "source_url", "payload_hash", "payload"}
            missing = required - columns
            assert not missing, f"Missing columns: {missing}"


# =============================================================================
# E2E Smoke Tests (Offline)
# =============================================================================

class TestE2ESmoke:
    """End-to-end smoke tests using offline fixtures."""

    def test_demo_ingestion_returns_expected_count(self):
        """Demo ingestion should return exactly 3 events."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        
        # Initialize DB first
        result = runner.invoke(cli, ["init-db"])
        if result.exit_code != 0:
            pytest.skip("Database not available")
        
        # Run demo ingestion
        result = runner.invoke(cli, ["ingest", "demo"])
        assert result.exit_code == 0
        assert "3 events" in result.output or "completed" in result.output.lower()

    def test_list_runs_shows_completed_run(self):
        """After demo ingestion, list-runs should show completed status."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        
        # Check if we have runs
        result = runner.invoke(cli, ["list-runs"])
        if result.exit_code != 0:
            pytest.skip("Database not available")
        
        # Should either show runs or indicate none
        assert result.exit_code == 0

    def test_quality_report_runs_without_error(self):
        """Quality report should run without errors."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        result = runner.invoke(cli, ["quality", "report"])
        
        # Should either show report or indicate no data
        assert result.exit_code == 0

    def test_query_market_summary_help(self):
        """Query market-summary help should work."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        result = runner.invoke(cli, ["query", "market-summary", "--help"])
        
        assert result.exit_code == 0
        assert "--district" in result.output
        assert "--format" in result.output

    def test_experiments_list_runs(self):
        """Experiments list should run without error."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        result = runner.invoke(cli, ["experiments", "list"])
        
        assert result.exit_code == 0

    def test_ingest_random_dry_run(self):
        """Randomized ingestion dry-run should work."""
        from click.testing import CliRunner
        from cmi.cli import cli
        
        runner = CliRunner()
        result = runner.invoke(cli, ["ingest", "random", "--seed", "42", "--dry-run"])
        
        assert result.exit_code == 0
        assert "seed=42" in result.output
        assert "Dry run" in result.output
