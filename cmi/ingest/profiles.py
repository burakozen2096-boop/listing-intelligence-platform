"""Filter profile management for ingestion control."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from cmi.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class FilterProfileSettings:
    """Settings for a filter profile."""

    max_pages: int | None = None
    max_listings: int | None = None
    event_count: int | None = None
    districts: list[str] | None = None
    price_min: int | None = None
    price_max: int | None = None
    room_count_min: int | None = None
    room_count_max: int | None = None
    request_delay_seconds: float = 3.0
    request_timeout_seconds: int = 30

    def to_dict(self) -> dict[str, Any]:
        """Convert settings to dictionary."""
        return {
            "max_pages": self.max_pages,
            "max_listings": self.max_listings,
            "event_count": self.event_count,
            "districts": self.districts,
            "price_min": self.price_min,
            "price_max": self.price_max,
            "room_count_min": self.room_count_min,
            "room_count_max": self.room_count_max,
            "request_delay_seconds": self.request_delay_seconds,
            "request_timeout_seconds": self.request_timeout_seconds,
        }


@dataclass
class FilterProfile:
    """A filter profile for controlling ingestion scope."""

    name: str
    description: str
    domain: str
    entity_type: str
    enabled: bool = True
    synthetic: bool = False
    live_allowed: bool = True
    requires_confirmation: bool = False
    settings: FilterProfileSettings = field(default_factory=FilterProfileSettings)

    def to_dict(self) -> dict[str, Any]:
        """Convert profile to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "domain": self.domain,
            "entity_type": self.entity_type,
            "enabled": self.enabled,
            "synthetic": self.synthetic,
            "live_allowed": self.live_allowed,
            "requires_confirmation": self.requires_confirmation,
            "settings": self.settings.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FilterProfile":
        """Create FilterProfile from dictionary.

        Args:
            data: Dictionary containing profile data.

        Returns:
            FilterProfile instance.
        """
        settings_data = data.get("settings", {})
        settings = FilterProfileSettings(
            max_pages=settings_data.get("max_pages"),
            max_listings=settings_data.get("max_listings"),
            event_count=settings_data.get("event_count"),
            districts=settings_data.get("districts"),
            price_min=settings_data.get("price_min"),
            price_max=settings_data.get("price_max"),
            room_count_min=settings_data.get("room_count_min"),
            room_count_max=settings_data.get("room_count_max"),
            request_delay_seconds=settings_data.get("request_delay_seconds", 3.0),
            request_timeout_seconds=settings_data.get("request_timeout_seconds", 30),
        )

        return cls(
            name=data["name"],
            description=data.get("description", ""),
            domain=data["domain"],
            entity_type=data["entity_type"],
            enabled=data.get("enabled", True),
            synthetic=data.get("synthetic", False),
            live_allowed=data.get("live_allowed", True),
            requires_confirmation=data.get("requires_confirmation", False),
            settings=settings,
        )


class ProfileLoader:
    """Loads and manages filter profiles from YAML configuration."""

    def __init__(self, config_path: Path | None = None):
        """Initialize profile loader.

        Args:
            config_path: Path to filter_profiles.yaml. Uses default if None.
        """
        if config_path is None:
            settings = get_settings()
            config_path = settings.project_root / "config" / "filter_profiles.yaml"

        self.config_path = config_path
        self._profiles: dict[str, FilterProfile] = {}
        self._default_profile: str | None = None
        self._loaded = False

    def _load(self) -> None:
        """Load profiles from YAML file."""
        if self._loaded:
            return

        if not self.config_path.exists():
            logger.warning(f"Profile config not found: {self.config_path}")
            self._loaded = True
            return

        try:
            content = self.config_path.read_text(encoding="utf-8")
            data = yaml.safe_load(content)

            profiles_data = data.get("profiles", {})
            for name, profile_data in profiles_data.items():
                try:
                    profile = FilterProfile.from_dict(profile_data)
                    self._profiles[name] = profile
                    logger.debug(f"Loaded profile: {name}")
                except (KeyError, TypeError) as e:
                    logger.warning(f"Invalid profile '{name}': {e}")

            self._default_profile = data.get("default_profile", "small")
            self._loaded = True
            logger.info(f"Loaded {len(self._profiles)} filter profiles")

        except yaml.YAMLError as e:
            logger.error(f"Failed to parse profile config: {e}")
            self._loaded = True

    def get_profile(self, name: str) -> FilterProfile | None:
        """Get a profile by name.

        Args:
            name: Profile name.

        Returns:
            FilterProfile if found, None otherwise.
        """
        self._load()
        return self._profiles.get(name)

    def get_default_profile(self) -> FilterProfile | None:
        """Get the default profile.

        Returns:
            Default FilterProfile if configured, None otherwise.
        """
        self._load()
        if self._default_profile:
            return self._profiles.get(self._default_profile)
        return None

    def list_profiles(self) -> list[str]:
        """List all available profile names.

        Returns:
            List of profile names.
        """
        self._load()
        return list(self._profiles.keys())

    def get_all_profiles(self) -> dict[str, FilterProfile]:
        """Get all profiles.

        Returns:
            Dictionary of profile name to FilterProfile.
        """
        self._load()
        return self._profiles.copy()


# Global loader instance
_loader: ProfileLoader | None = None


def get_profile_loader() -> ProfileLoader:
    """Get the global profile loader instance."""
    global _loader
    if _loader is None:
        _loader = ProfileLoader()
    return _loader


def load_filter_profile(name: str) -> FilterProfile | None:
    """Load a filter profile by name.

    Args:
        name: Profile name.

    Returns:
        FilterProfile if found, None otherwise.
    """
    return get_profile_loader().get_profile(name)


def list_filter_profiles() -> list[str]:
    """List all available filter profile names."""
    return get_profile_loader().list_profiles()
