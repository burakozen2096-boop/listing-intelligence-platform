"""Tests for InsideAirbnb manifest parsing and detection."""

import pytest
from pathlib import Path
from datetime import date

from cmi.ingest.insideairbnb.loader import (
    load_manifest,
    get_manifest_snapshots,
    DEFAULT_MANIFEST_PATH,
)


class TestManifestParsing:
    """Tests for manifest loading and parsing."""
    
    def test_load_manifest_default_path(self):
        """Test loading manifest from default path."""
        manifest = load_manifest()
        
        assert manifest is not None
        assert "cities" in manifest
        assert "metadata" in manifest
    
    def test_load_manifest_has_mvp_cities(self):
        """Test that manifest contains MVP cities."""
        manifest = load_manifest()
        
        mvp_cities = ["amsterdam", "london", "barcelona", "paris", "rome"]
        for city in mvp_cities:
            assert city in manifest["cities"], f"Missing MVP city: {city}"
    
    def test_get_manifest_snapshots_all(self):
        """Test extracting all snapshots from manifest."""
        manifest = load_manifest()
        snapshots = get_manifest_snapshots(manifest)
        
        assert len(snapshots) > 0
        
        # Check structure
        for snap in snapshots:
            assert "city" in snap
            assert "snapshot_date" in snap
            assert "dataset_type" in snap
            assert "url" in snap
    
    def test_get_manifest_snapshots_filtered(self):
        """Test extracting snapshots filtered by city."""
        manifest = load_manifest()
        
        amsterdam_snaps = get_manifest_snapshots(manifest, city="amsterdam")
        all_snaps = get_manifest_snapshots(manifest)
        
        assert len(amsterdam_snaps) > 0
        assert len(amsterdam_snaps) < len(all_snaps)
        
        for snap in amsterdam_snaps:
            assert snap["city"] == "amsterdam"
    
    def test_manifest_metadata(self):
        """Test manifest metadata structure."""
        manifest = load_manifest()
        metadata = manifest.get("metadata", {})
        
        assert "version" in metadata
        assert "mvp_cities" in metadata
        assert "dataset_types" in metadata
    
    def test_snapshot_has_fixture_flag(self):
        """Test that snapshots have has_fixture flag."""
        manifest = load_manifest()
        snapshots = get_manifest_snapshots(manifest, city="amsterdam")
        
        # At least one Amsterdam snapshot should have fixture
        fixture_snaps = [s for s in snapshots if s.get("has_fixture")]
        assert len(fixture_snaps) >= 1, "Expected at least one Amsterdam fixture"


class TestManifestNotFound:
    """Tests for missing manifest handling."""
    
    def test_load_manifest_missing_file(self):
        """Test error handling for missing manifest."""
        with pytest.raises(FileNotFoundError):
            load_manifest(Path("/nonexistent/manifest.yaml"))
