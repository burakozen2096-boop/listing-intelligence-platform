"""Randomized profile generation for experiment runs."""

import logging
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from cmi.config import get_settings
from cmi.ingest.profiles import FilterProfile, FilterProfileSettings

logger = logging.getLogger(__name__)


@dataclass
class RandomizedProfile:
    """A randomized filter profile with recorded seed."""
    
    seed: int
    base_profile: str
    districts: list[str]
    price_min: int | None
    price_max: int | None
    room_count_min: int | None
    room_count_max: int | None
    max_pages: int
    max_listings: int
    
    def to_filter_profile(self) -> FilterProfile:
        """Convert to a FilterProfile instance."""
        settings = FilterProfileSettings(
            max_pages=self.max_pages,
            max_listings=self.max_listings,
            districts=self.districts,
            price_min=self.price_min,
            price_max=self.price_max,
            room_count_min=self.room_count_min,
            room_count_max=self.room_count_max,
            request_delay_seconds=3.0,
            request_timeout_seconds=30,
        )
        
        return FilterProfile(
            name=f"random_{self.seed}",
            description=f"Randomized profile (seed={self.seed})",
            domain="sahibinden",
            entity_type="housing_sale",
            enabled=True,
            synthetic=False,
            live_allowed=True,
            requires_confirmation=False,
            settings=settings,
        )
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "seed": self.seed,
            "base_profile": self.base_profile,
            "districts": self.districts,
            "price_min": self.price_min,
            "price_max": self.price_max,
            "room_count_min": self.room_count_min,
            "room_count_max": self.room_count_max,
            "max_pages": self.max_pages,
            "max_listings": self.max_listings,
        }


class ProfileRandomizer:
    """Generate randomized profiles within safe bounds."""
    
    def __init__(self, config_path: Path | None = None):
        """Initialize randomizer with configuration."""
        if config_path is None:
            settings = get_settings()
            config_path = settings.project_root / "config" / "filter_profiles.yaml"
        
        self.config_path = config_path
        self._config: dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self) -> None:
        """Load randomization config from YAML."""
        if not self.config_path.exists():
            logger.warning(f"Config not found: {self.config_path}")
            self._set_defaults()
            return
        
        try:
            content = self.config_path.read_text(encoding="utf-8")
            data = yaml.safe_load(content)
            self._config = data.get("randomization", {})
            
            if not self._config:
                self._set_defaults()
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self._set_defaults()
    
    def _set_defaults(self) -> None:
        """Set default randomization config."""
        self._config = {
            "allowed_districts": ["Kadıköy", "Beşiktaş", "Üsküdar"],
            "price_buckets": [
                [1000000, 5000000],
                [5000000, 10000000],
            ],
            "room_count_options": [[2, 4]],
            "max_random_listings": 30,
            "max_random_pages": 2,
        }
    
    def generate(self, seed: int | None = None, base_profile: str = "small") -> RandomizedProfile:
        """Generate a randomized profile.
        
        Args:
            seed: Random seed for reproducibility. Auto-generated if None.
            base_profile: Base profile name for reference.
            
        Returns:
            RandomizedProfile with randomized parameters.
        """
        if seed is None:
            seed = random.randint(0, 2**31 - 1)
        
        # Set seed for reproducibility
        rng = random.Random(seed)
        
        # Select random districts (1-3)
        allowed_districts = self._config.get("allowed_districts", ["Kadıköy"])
        num_districts = rng.randint(1, min(3, len(allowed_districts)))
        districts = rng.sample(allowed_districts, num_districts)
        
        # Select random price bucket
        price_buckets = self._config.get("price_buckets", [[1000000, 10000000]])
        price_bucket = rng.choice(price_buckets)
        price_min, price_max = price_bucket[0], price_bucket[1]
        
        # Select random room count range (or None for any)
        room_options = self._config.get("room_count_options", [])
        if room_options and rng.random() > 0.3:  # 70% chance to filter by rooms
            room_range = rng.choice(room_options)
            room_count_min, room_count_max = room_range[0], room_range[1]
        else:
            room_count_min, room_count_max = None, None
        
        # Bounded max values
        max_listings = self._config.get("max_random_listings", 30)
        max_pages = self._config.get("max_random_pages", 2)
        
        return RandomizedProfile(
            seed=seed,
            base_profile=base_profile,
            districts=districts,
            price_min=price_min,
            price_max=price_max,
            room_count_min=room_count_min,
            room_count_max=room_count_max,
            max_pages=max_pages,
            max_listings=max_listings,
        )
    
    def regenerate(self, seed: int) -> RandomizedProfile:
        """Regenerate a profile with the same seed (reproducible)."""
        return self.generate(seed=seed)
