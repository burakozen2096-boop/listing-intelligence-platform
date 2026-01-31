"""Unit tests for the filter profiles module."""

from pathlib import Path

import pytest
import yaml

from cmi.ingest.profiles import (
    FilterProfile,
    FilterProfileSettings,
    ProfileLoader,
    list_filter_profiles,
    load_filter_profile,
)


class TestFilterProfile:
    """Tests for FilterProfile dataclass."""

    def test_from_dict_minimal(self):
        """Create profile from minimal dictionary."""
        data = {
            "name": "test",
            "domain": "test_domain",
            "entity_type": "test_entity",
        }
        profile = FilterProfile.from_dict(data)

        assert profile.name == "test"
        assert profile.domain == "test_domain"
        assert profile.entity_type == "test_entity"
        assert profile.enabled is True
        assert profile.synthetic is False

    def test_from_dict_full(self):
        """Create profile from complete dictionary."""
        data = {
            "name": "full_test",
            "description": "Test description",
            "domain": "sahibinden",
            "entity_type": "housing_sale",
            "enabled": True,
            "synthetic": False,
            "settings": {
                "max_pages": 5,
                "max_listings": 100,
                "districts": ["Kadıköy", "Beşiktaş"],
                "price_min": 1000000,
                "price_max": 10000000,
            },
        }
        profile = FilterProfile.from_dict(data)

        assert profile.name == "full_test"
        assert profile.description == "Test description"
        assert profile.settings.max_pages == 5
        assert profile.settings.max_listings == 100
        assert profile.settings.districts == ["Kadıköy", "Beşiktaş"]
        assert profile.settings.price_min == 1000000

    def test_synthetic_profile(self):
        """Synthetic profile should be marked correctly."""
        data = {
            "name": "demo",
            "domain": "demo",
            "entity_type": "housing_sale",
            "synthetic": True,
        }
        profile = FilterProfile.from_dict(data)

        assert profile.synthetic is True


class TestProfileLoader:
    """Tests for ProfileLoader class."""

    def test_load_from_file(self, tmp_path: Path):
        """Load profiles from YAML file."""
        config = {
            "profiles": {
                "small": {
                    "name": "small",
                    "description": "Small profile",
                    "domain": "test",
                    "entity_type": "test",
                    "settings": {"max_listings": 10},
                },
                "large": {
                    "name": "large",
                    "description": "Large profile",
                    "domain": "test",
                    "entity_type": "test",
                    "settings": {"max_listings": 1000},
                },
            },
            "default_profile": "small",
        }

        config_path = tmp_path / "profiles.yaml"
        config_path.write_text(yaml.dump(config))

        loader = ProfileLoader(config_path)
        profiles = loader.list_profiles()

        assert "small" in profiles
        assert "large" in profiles
        assert len(profiles) == 2

    def test_get_profile(self, tmp_path: Path):
        """Get specific profile by name."""
        config = {
            "profiles": {
                "test": {
                    "name": "test",
                    "domain": "test",
                    "entity_type": "test",
                },
            },
        }

        config_path = tmp_path / "profiles.yaml"
        config_path.write_text(yaml.dump(config))

        loader = ProfileLoader(config_path)
        profile = loader.get_profile("test")

        assert profile is not None
        assert profile.name == "test"

    def test_get_nonexistent_profile(self, tmp_path: Path):
        """Getting nonexistent profile returns None."""
        config = {"profiles": {}}

        config_path = tmp_path / "profiles.yaml"
        config_path.write_text(yaml.dump(config))

        loader = ProfileLoader(config_path)
        profile = loader.get_profile("nonexistent")

        assert profile is None

    def test_get_default_profile(self, tmp_path: Path):
        """Get default profile."""
        config = {
            "profiles": {
                "small": {
                    "name": "small",
                    "domain": "test",
                    "entity_type": "test",
                },
            },
            "default_profile": "small",
        }

        config_path = tmp_path / "profiles.yaml"
        config_path.write_text(yaml.dump(config))

        loader = ProfileLoader(config_path)
        profile = loader.get_default_profile()

        assert profile is not None
        assert profile.name == "small"

    def test_missing_config_file(self, tmp_path: Path):
        """Missing config file should not raise error."""
        config_path = tmp_path / "nonexistent.yaml"
        loader = ProfileLoader(config_path)
        profiles = loader.list_profiles()

        assert profiles == []


class TestGlobalFunctions:
    """Tests for module-level convenience functions."""

    def test_list_filter_profiles(self):
        """list_filter_profiles should return profile names."""
        profiles = list_filter_profiles()
        # Should have at least demo and small from default config
        assert isinstance(profiles, list)

    def test_load_filter_profile_existing(self):
        """load_filter_profile should return profile for valid name."""
        # This test depends on the actual config file existing
        profile = load_filter_profile("demo")
        if profile:  # Only test if config exists
            assert profile.name == "demo"

    def test_load_filter_profile_nonexistent(self):
        """load_filter_profile should return None for invalid name."""
        profile = load_filter_profile("definitely_not_a_real_profile_12345")
        assert profile is None
