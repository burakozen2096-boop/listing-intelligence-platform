"""InsideAirbnb ingestion module.

Provides CSV-based ingestion from InsideAirbnb snapshot datasets.
"""

from cmi.ingest.insideairbnb.loader import (
    load_listings_csv,
    register_source_file,
    get_source_file_status,
    download_snapshot,
    fetch_and_load_snapshot,
    get_manifest_url,
)

__all__ = [
    "load_listings_csv",
    "register_source_file",
    "get_source_file_status",
    "download_snapshot",
    "fetch_and_load_snapshot",
    "get_manifest_url",
]
