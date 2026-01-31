"""HTML parser for sahibinden.com housing listings."""

import logging
import re
from dataclasses import dataclass
from typing import Any

from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)


@dataclass
class ParsedListing:
    """Parsed housing listing data."""

    listing_id: str
    title: str | None = None
    price: int | None = None
    currency: str = "TRY"
    area_m2: float | None = None
    room_count: int | None = None
    bathroom_count: int | None = None
    floor: int | None = None
    total_floors: int | None = None
    building_age: int | None = None
    heating_type: str | None = None
    district: str | None = None
    neighborhood: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    listing_date: str | None = None
    features: list[str] | None = None
    description: str | None = None
    images: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "listing_id": self.listing_id,
            "title": self.title,
            "price": self.price,
            "currency": self.currency,
            "area_m2": self.area_m2,
            "room_count": self.room_count,
            "bathroom_count": self.bathroom_count,
            "floor": self.floor,
            "total_floors": self.total_floors,
            "building_age": self.building_age,
            "heating_type": self.heating_type,
            "district": self.district,
            "neighborhood": self.neighborhood,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "listing_date": self.listing_date,
            "features": self.features,
            "description": self.description,
            "images": self.images,
        }


class HousingParser:
    """Parser for sahibinden.com housing listings."""

    def __init__(self):
        """Initialize the parser."""
        self.domain = "sahibinden"
        self.entity_type = "housing_sale"

    def parse_listing_page(self, html: str, listing_id: str) -> ParsedListing:
        """Parse a single listing detail page.

        Args:
            html: HTML content of the listing page.
            listing_id: The listing ID from the URL.

        Returns:
            ParsedListing with extracted data.
        """
        soup = BeautifulSoup(html, "lxml")
        listing = ParsedListing(listing_id=listing_id)

        # Title
        listing.title = self._extract_title(soup)

        # Price
        price_data = self._extract_price(soup)
        if price_data:
            listing.price = price_data.get("price")
            listing.currency = price_data.get("currency", "TRY")

        # Location
        location = self._extract_location(soup)
        if location:
            listing.district = location.get("district")
            listing.neighborhood = location.get("neighborhood")

        # Property details from info table
        details = self._extract_property_details(soup)
        listing.area_m2 = details.get("area_m2")
        listing.room_count = details.get("room_count")
        listing.bathroom_count = details.get("bathroom_count")
        listing.floor = details.get("floor")
        listing.total_floors = details.get("total_floors")
        listing.building_age = details.get("building_age")
        listing.heating_type = details.get("heating_type")
        listing.listing_date = details.get("listing_date")

        # Features
        listing.features = self._extract_features(soup)

        # Description
        listing.description = self._extract_description(soup)

        # Images
        listing.images = self._extract_images(soup)

        # Coordinates
        coords = self._extract_coordinates(soup)
        if coords:
            listing.latitude = coords.get("lat")
            listing.longitude = coords.get("lng")

        logger.debug(f"Parsed listing {listing_id}: {listing.title}")
        return listing

    def _extract_title(self, soup: BeautifulSoup) -> str | None:
        """Extract listing title."""
        # Try common title selectors
        selectors = [
            "h1.classifiedDetailTitle",
            ".classifiedDetailTitle h1",
            "h1[data-v-title]",
            ".classified-title",
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)

        # Fallback to first h1
        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)

        return None

    def _extract_price(self, soup: BeautifulSoup) -> dict[str, Any] | None:
        """Extract price and currency."""
        # Try common price selectors
        selectors = [
            ".classifiedInfo h3",
            ".classified-price-info",
            "[data-price]",
            ".price-container",
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                return self._parse_price_text(text)

        return None

    def _parse_price_text(self, text: str) -> dict[str, Any] | None:
        """Parse price text like '5.500.000 TL' into components."""
        if not text:
            return None

        # Remove currency symbols and whitespace
        text = text.upper().strip()

        # Determine currency
        currency = "TRY"
        if "USD" in text or "$" in text:
            currency = "USD"
        elif "EUR" in text or "€" in text:
            currency = "EUR"
        elif "GBP" in text or "£" in text:
            currency = "GBP"

        # Extract numeric value
        # Handle Turkish format: 5.500.000 (dots as thousand separators)
        numbers = re.findall(r"[\d.]+", text)
        if numbers:
            # Take the longest number (most likely the price)
            price_str = max(numbers, key=len)
            # Remove dots (thousand separators) and convert
            try:
                price = int(price_str.replace(".", ""))
                return {"price": price, "currency": currency}
            except ValueError:
                pass

        return None

    def _extract_location(self, soup: BeautifulSoup) -> dict[str, str] | None:
        """Extract location from breadcrumb or location section."""
        location = {}

        # Try breadcrumb
        breadcrumb = soup.select(".breadcrumb li a, .breadcrumb-item a")
        if breadcrumb:
            # Typically: Home > Category > City > District > Neighborhood
            parts = [a.get_text(strip=True) for a in breadcrumb]
            if len(parts) >= 4:
                location["district"] = parts[-2] if len(parts) > 2 else None
                location["neighborhood"] = parts[-1] if len(parts) > 1 else None

        # Try location info section
        loc_section = soup.select_one(".classifiedInfo .location, .address-info")
        if loc_section:
            text = loc_section.get_text(strip=True)
            # Parse "District / Neighborhood" format
            if "/" in text:
                parts = [p.strip() for p in text.split("/")]
                if len(parts) >= 2:
                    location["district"] = parts[0]
                    location["neighborhood"] = parts[1]

        return location if location else None

    def _extract_property_details(self, soup: BeautifulSoup) -> dict[str, Any]:
        """Extract property details from info table."""
        details: dict[str, Any] = {}

        # Find info table rows
        info_rows = soup.select(".classifiedInfoList li, .info-table tr, .classified-info-item")

        for row in info_rows:
            label_elem = row.select_one(".label, th, .info-label")
            value_elem = row.select_one(".value, td, .info-value")

            if not label_elem or not value_elem:
                continue

            label = label_elem.get_text(strip=True).lower()
            value = value_elem.get_text(strip=True)

            # Map labels to fields
            if "m²" in label or "brüt" in label or "net" in label:
                details["area_m2"] = self._parse_area(value)
            elif "oda" in label:
                details["room_count"] = self._parse_room_count(value)
            elif "banyo" in label:
                details["bathroom_count"] = self._parse_int(value)
            elif "kat" in label and "bina" not in label:
                details["floor"] = self._parse_floor(value)
            elif "bina" in label and "kat" in label:
                details["total_floors"] = self._parse_int(value)
            elif "yaş" in label or "bina yaşı" in label:
                details["building_age"] = self._parse_int(value)
            elif "ısıtma" in label:
                details["heating_type"] = value
            elif "tarih" in label or "ilan" in label:
                details["listing_date"] = value

        return details

    def _extract_features(self, soup: BeautifulSoup) -> list[str] | None:
        """Extract property features."""
        features = []

        # Try common feature list selectors
        feature_items = soup.select(".classifiedProperties li, .feature-list li, .property-features span")

        for item in feature_items:
            text = item.get_text(strip=True)
            if text:
                features.append(text)

        return features if features else None

    def _extract_description(self, soup: BeautifulSoup) -> str | None:
        """Extract listing description."""
        desc_elem = soup.select_one(".classifiedDescription, .description-content, #description")
        if desc_elem:
            return desc_elem.get_text(strip=True)
        return None

    def _extract_images(self, soup: BeautifulSoup) -> list[str] | None:
        """Extract image URLs."""
        images = []

        # Try gallery images
        img_elements = soup.select(".classifiedGallery img, .gallery-item img, [data-src]")

        for img in img_elements:
            src = img.get("data-src") or img.get("src")
            if src and not src.startswith("data:"):
                images.append(src)

        return images if images else None

    def _extract_coordinates(self, soup: BeautifulSoup) -> dict[str, float] | None:
        """Extract latitude/longitude from map data."""
        # Try data attributes
        map_elem = soup.select_one("[data-lat][data-lng], .map-container")
        if map_elem:
            try:
                lat = float(map_elem.get("data-lat", 0))
                lng = float(map_elem.get("data-lng", 0))
                if lat and lng:
                    return {"lat": lat, "lng": lng}
            except (ValueError, TypeError):
                pass

        # Try script content for coordinates
        scripts = soup.find_all("script")
        for script in scripts:
            if script.string and ("lat" in script.string or "longitude" in script.string):
                # Simple regex to find coordinates
                lat_match = re.search(r'"lat(?:itude)?"\s*:\s*([\d.]+)', script.string)
                lng_match = re.search(r'"lng|lon(?:gitude)?"\s*:\s*([\d.]+)', script.string)
                if lat_match and lng_match:
                    try:
                        return {
                            "lat": float(lat_match.group(1)),
                            "lng": float(lng_match.group(1)),
                        }
                    except ValueError:
                        pass

        return None

    def _parse_area(self, value: str) -> float | None:
        """Parse area value like '120 m²'."""
        match = re.search(r"([\d.,]+)", value)
        if match:
            try:
                return float(match.group(1).replace(",", "."))
            except ValueError:
                pass
        return None

    def _parse_room_count(self, value: str) -> int | None:
        """Parse room count like '3+1' -> 4."""
        match = re.search(r"(\d+)\s*\+\s*(\d+)", value)
        if match:
            try:
                return int(match.group(1)) + int(match.group(2))
            except ValueError:
                pass

        # Simple number
        match = re.search(r"(\d+)", value)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                pass

        return None

    def _parse_floor(self, value: str) -> int | None:
        """Parse floor number."""
        # Handle special cases
        value_lower = value.lower()
        if "giriş" in value_lower or "zemin" in value_lower:
            return 0
        if "bodrum" in value_lower:
            return -1

        return self._parse_int(value)

    def _parse_int(self, value: str) -> int | None:
        """Parse integer from string."""
        match = re.search(r"(\d+)", value)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                pass
        return None

    def parse_search_page(self, html: str) -> list[dict[str, str]]:
        """Parse a search results page to extract listing links.

        Args:
            html: HTML content of the search page.

        Returns:
            List of dicts with listing_id and url.
        """
        soup = BeautifulSoup(html, "lxml")
        listings = []

        # Find listing rows
        selectors = [
            ".searchResultsItem",
            ".classified-item",
            "tr.searchResultsItem",
            "[data-id]",
        ]

        for selector in selectors:
            items = soup.select(selector)
            if items:
                for item in items:
                    listing_data = self._extract_listing_link(item)
                    if listing_data:
                        listings.append(listing_data)
                break

        logger.debug(f"Found {len(listings)} listings on search page")
        return listings

    def _extract_listing_link(self, item: Tag) -> dict[str, str] | None:
        """Extract listing ID and URL from a search result item."""
        # Try data-id attribute
        listing_id = item.get("data-id")

        # Find link
        link = item.select_one("a[href*='/ilan/']")
        if not link:
            link = item.select_one("a.classifiedTitle, a.listing-link")

        if not link:
            return None

        href = link.get("href", "")
        if not href:
            return None

        # Extract ID from URL if not found
        if not listing_id:
            match = re.search(r"/(\d+)(?:/|$|\?)", href)
            if match:
                listing_id = match.group(1)

        if not listing_id:
            return None

        # Build full URL if relative
        if href.startswith("/"):
            href = f"https://www.sahibinden.com{href}"

        return {"listing_id": str(listing_id), "url": href}
