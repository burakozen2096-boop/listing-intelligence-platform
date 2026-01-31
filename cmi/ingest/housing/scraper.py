"""Housing scraper for sahibinden.com Istanbul sale listings."""

import logging
from typing import Any

from cmi.db.connect import get_connection_context
from cmi.ingest.base import (
    complete_ingestion_run,
    create_ingestion_run,
    insert_raw_event,
)
from cmi.ingest.http import PoliteHttpClient
from cmi.ingest.housing.parser import HousingParser, ParsedListing
from cmi.ingest.profiles import FilterProfile, load_filter_profile

logger = logging.getLogger(__name__)

# Base URLs for sahibinden.com
BASE_URL = "https://www.sahibinden.com"
SEARCH_URL = f"{BASE_URL}/satilik-daire/istanbul"


class HousingScraper:
    """Scraper for Istanbul sale housing listings from sahibinden.com."""

    def __init__(self, profile: FilterProfile | None = None):
        """Initialize scraper.

        Args:
            profile: Filter profile to use. Loads 'small' if None.
        """
        self.profile = profile or load_filter_profile("small")
        if self.profile is None:
            raise ValueError("No filter profile available")

        self.parser = HousingParser()
        self.http_client: PoliteHttpClient | None = None

        # Run state
        self.run_id: str | None = None
        self.events_inserted = 0
        self.errors: list[str] = []

    def run(self) -> dict[str, Any]:
        """Execute the scraping run.

        Returns:
            Dictionary with run results.
        """
        logger.info(f"Starting housing scraper with profile: {self.profile.name}")

        # Check if synthetic profile
        if self.profile.synthetic:
            logger.info("Synthetic profile detected, running demo ingestion")
            from cmi.ingest.base import run_demo_ingestion
            return run_demo_ingestion()

        # Create ingestion run
        self.run_id = create_ingestion_run(
            domain="sahibinden",
            entity_type="housing_sale",
            filter_profile=self.profile.name,
            metadata={
                "max_pages": self.profile.settings.max_pages,
                "max_listings": self.profile.settings.max_listings,
                "districts": self.profile.settings.districts,
            },
        )

        try:
            with PoliteHttpClient() as client:
                self.http_client = client
                self._execute_scrape()

            # Complete run successfully
            complete_ingestion_run(
                self.run_id,
                status="completed",
                event_count=self.events_inserted,
            )

            stats = self.http_client.get_stats() if self.http_client else {}
            return {
                "run_id": self.run_id,
                "status": "completed",
                "event_count": self.events_inserted,
                "profile": self.profile.name,
                "http_stats": stats,
                "errors": self.errors,
            }

        except Exception as e:
            logger.exception(f"Scraper failed: {e}")
            complete_ingestion_run(
                self.run_id,
                status="failed",
                event_count=self.events_inserted,
                error_message=str(e),
            )
            raise

    def _execute_scrape(self) -> None:
        """Execute the actual scraping logic."""
        if not self.http_client:
            raise RuntimeError("HTTP client not initialized")

        max_pages = self.profile.settings.max_pages or 1
        max_listings = self.profile.settings.max_listings or 10

        listings_found: list[dict[str, str]] = []
        page = 0

        # Fetch search pages
        while page < max_pages and len(listings_found) < max_listings:
            try:
                search_url = self._build_search_url(page)
                logger.info(f"Fetching search page {page + 1}: {search_url}")

                html = self.http_client.get(search_url)
                page_listings = self.parser.parse_search_page(html)

                if not page_listings:
                    logger.info("No more listings found, stopping pagination")
                    break

                listings_found.extend(page_listings)
                page += 1

            except Exception as e:
                error_msg = f"Error fetching search page {page}: {e}"
                logger.error(error_msg)
                self.errors.append(error_msg)
                break

        # Limit to max_listings
        listings_to_process = listings_found[:max_listings]
        logger.info(f"Processing {len(listings_to_process)} listings")

        # Fetch and parse each listing
        for listing_info in listings_to_process:
            try:
                self._process_listing(listing_info)
            except Exception as e:
                error_msg = f"Error processing listing {listing_info.get('listing_id')}: {e}"
                logger.error(error_msg)
                self.errors.append(error_msg)

    def _build_search_url(self, page: int) -> str:
        """Build search URL with filters and pagination.

        Args:
            page: Page number (0-indexed).

        Returns:
            Complete search URL.
        """
        params = []

        # Pagination (20 listings per page)
        if page > 0:
            params.append(f"pagingOffset={page * 20}")

        # District filter
        if self.profile.settings.districts:
            # Note: Sahibinden uses specific district codes
            # For now, we use the base Istanbul URL
            # District filtering would require mapping names to codes
            pass

        # Price filters
        if self.profile.settings.price_min:
            params.append(f"price_min={self.profile.settings.price_min}")
        if self.profile.settings.price_max:
            params.append(f"price_max={self.profile.settings.price_max}")

        url = SEARCH_URL
        if params:
            url += "?" + "&".join(params)

        return url

    def _process_listing(self, listing_info: dict[str, str]) -> None:
        """Process a single listing.

        Args:
            listing_info: Dict with listing_id and url.
        """
        listing_id = listing_info["listing_id"]
        url = listing_info["url"]

        logger.debug(f"Processing listing {listing_id}")

        # Fetch listing page
        html = self.http_client.get(url)

        # Parse listing
        parsed = self.parser.parse_listing_page(html, listing_id)

        # Insert raw event
        insert_raw_event(
            run_id=self.run_id,
            source_url=url,
            domain="sahibinden",
            entity_type="housing_sale",
            payload=parsed.to_dict(),
            listing_id=listing_id,
        )

        self.events_inserted += 1
        logger.info(f"Inserted listing {listing_id}: {parsed.title}")


def run_housing_scraper(profile_name: str | None = None) -> dict[str, Any]:
    """Run the housing scraper with specified profile.

    Args:
        profile_name: Name of filter profile to use. Uses default if None.

    Returns:
        Dictionary with run results.
    """
    profile = None
    if profile_name:
        profile = load_filter_profile(profile_name)
        if profile is None:
            raise ValueError(f"Profile not found: {profile_name}")

    scraper = HousingScraper(profile)
    return scraper.run()
