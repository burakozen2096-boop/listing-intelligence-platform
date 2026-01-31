"""Unit tests for the housing parser module."""

import pytest

from cmi.ingest.housing.parser import HousingParser, ParsedListing


class TestParsedListing:
    """Tests for ParsedListing dataclass."""

    def test_to_dict(self):
        """to_dict should return all fields."""
        listing = ParsedListing(
            listing_id="12345",
            title="Test Listing",
            price=1500000,
            currency="TRY",
            area_m2=100.0,
            room_count=4,
        )

        result = listing.to_dict()

        assert result["listing_id"] == "12345"
        assert result["title"] == "Test Listing"
        assert result["price"] == 1500000
        assert result["area_m2"] == 100.0
        assert result["room_count"] == 4

    def test_default_currency(self):
        """Default currency should be TRY."""
        listing = ParsedListing(listing_id="123")
        assert listing.currency == "TRY"


class TestHousingParser:
    """Tests for HousingParser class."""

    @pytest.fixture
    def parser(self):
        """Create parser instance."""
        return HousingParser()

    def test_parse_price_text_tl(self, parser):
        """Parse Turkish Lira price."""
        result = parser._parse_price_text("5.500.000 TL")
        assert result == {"price": 5500000, "currency": "TRY"}

    def test_parse_price_text_usd(self, parser):
        """Parse USD price."""
        result = parser._parse_price_text("150.000 USD")
        assert result == {"price": 150000, "currency": "USD"}

    def test_parse_price_text_eur(self, parser):
        """Parse EUR price."""
        result = parser._parse_price_text("200.000 EUR")
        assert result == {"price": 200000, "currency": "EUR"}

    def test_parse_price_text_empty(self, parser):
        """Empty price text returns None."""
        result = parser._parse_price_text("")
        assert result is None

    def test_parse_area(self, parser):
        """Parse area value."""
        assert parser._parse_area("120 m²") == 120.0
        assert parser._parse_area("85,5 m²") == 85.5
        assert parser._parse_area("150") == 150.0

    def test_parse_room_count_plus_format(self, parser):
        """Parse room count in 3+1 format."""
        assert parser._parse_room_count("3+1") == 4
        assert parser._parse_room_count("2+1") == 3
        assert parser._parse_room_count("4+2") == 6

    def test_parse_room_count_simple(self, parser):
        """Parse simple room count."""
        assert parser._parse_room_count("3") == 3
        assert parser._parse_room_count("5 oda") == 5

    def test_parse_floor_ground(self, parser):
        """Parse ground floor variations."""
        assert parser._parse_floor("Giriş Kat") == 0
        assert parser._parse_floor("Zemin") == 0

    def test_parse_floor_basement(self, parser):
        """Parse basement floor."""
        assert parser._parse_floor("Bodrum") == -1

    def test_parse_floor_number(self, parser):
        """Parse numbered floor."""
        assert parser._parse_floor("5. Kat") == 5
        assert parser._parse_floor("12") == 12

    def test_parse_int(self, parser):
        """Parse integer from string."""
        assert parser._parse_int("10 yıl") == 10
        assert parser._parse_int("15") == 15
        assert parser._parse_int("abc") is None

    def test_parse_listing_page_minimal(self, parser):
        """Parse minimal listing HTML."""
        html = """
        <html>
        <body>
            <h1>Test Kadıköy 3+1 Daire</h1>
        </body>
        </html>
        """
        result = parser.parse_listing_page(html, "12345")

        assert result.listing_id == "12345"
        assert result.title == "Test Kadıköy 3+1 Daire"

    def test_parse_search_page_empty(self, parser):
        """Parse empty search page."""
        html = "<html><body></body></html>"
        result = parser.parse_search_page(html)
        assert result == []

    def test_extract_listing_link(self, parser):
        """Extract listing link from search item."""
        from bs4 import BeautifulSoup

        html = """
        <tr class="searchResultsItem" data-id="12345">
            <td><a href="/ilan/satilik-daire/12345">Listing</a></td>
        </tr>
        """
        soup = BeautifulSoup(html, "lxml")
        item = soup.select_one(".searchResultsItem")

        result = parser._extract_listing_link(item)

        assert result is not None
        assert result["listing_id"] == "12345"
        assert "12345" in result["url"]


class TestParserEdgeCases:
    """Edge case tests for parser."""

    @pytest.fixture
    def parser(self):
        return HousingParser()

    def test_unicode_handling(self, parser):
        """Parser should handle Turkish characters."""
        html = """
        <html>
        <body>
            <h1>Şişli Güneşli 2+1 Satılık Daire</h1>
        </body>
        </html>
        """
        result = parser.parse_listing_page(html, "123")
        assert "Şişli" in result.title

    def test_missing_elements(self, parser):
        """Parser should handle missing elements gracefully."""
        html = "<html><body></body></html>"
        result = parser.parse_listing_page(html, "123")

        assert result.listing_id == "123"
        assert result.title is None
        assert result.price is None

    def test_malformed_price(self, parser):
        """Parser should handle malformed price."""
        result = parser._parse_price_text("Fiyat yok")
        assert result is None
