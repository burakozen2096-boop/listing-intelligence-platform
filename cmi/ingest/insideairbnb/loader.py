"""InsideAirbnb CSV loader module.

Loads listings, calendar, and reviews CSVs into raw schema.
Also provides manifest parsing, snapshot detection, and file download.
Supports both plain CSV and gzipped CSV files.
"""

import csv
import gzip
import hashlib
import json
import logging
import urllib.request
import urllib.error
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from cmi.db.connect import get_connection_context
from cmi.ingest.base import create_ingestion_run, complete_ingestion_run, insert_raw_event

logger = logging.getLogger(__name__)

# Default manifest path
DEFAULT_MANIFEST_PATH = Path(__file__).parent.parent.parent.parent / "config" / "insideairbnb_manifest.yaml"

# Default data directory (gitignored)
DEFAULT_DATA_DIR = Path(__file__).parent.parent.parent.parent / "data" / "insideairbnb" / "raw"


def compute_file_hash(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def register_source_file(
    city: str,
    dataset_type: str,
    snapshot_date: date,
    url: str,
    file_path: str | None = None,
    sha256: str | None = None,
    file_size_bytes: int | None = None,
    status: str = "pending",
) -> int:
    """Register a source file in the registry.
    
    Returns the source_file id.
    """
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.source_files 
                    (city, dataset_type, snapshot_date, url, file_path, sha256, file_size_bytes, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (city, dataset_type, snapshot_date) 
                DO UPDATE SET
                    url = EXCLUDED.url,
                    file_path = EXCLUDED.file_path,
                    sha256 = EXCLUDED.sha256,
                    file_size_bytes = EXCLUDED.file_size_bytes,
                    status = EXCLUDED.status
                RETURNING id
                """,
                (city, dataset_type, snapshot_date, url, file_path, sha256, file_size_bytes, status),
            )
            result = cur.fetchone()
            source_id = result[0] if result else None
        conn.commit()
    
    logger.info(f"Registered source file: {city}/{dataset_type}/{snapshot_date} (id={source_id})")
    return source_id


def update_source_file_status(
    city: str,
    dataset_type: str,
    snapshot_date: date,
    status: str,
    run_id: str | None = None,
    row_count: int | None = None,
    error_message: str | None = None,
) -> None:
    """Update the status of a source file."""
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            if status == "loaded":
                cur.execute(
                    """
                    UPDATE raw.source_files
                    SET status = %s, loaded_at = NOW(), run_id = %s, row_count = %s, error_message = %s
                    WHERE city = %s AND dataset_type = %s AND snapshot_date = %s
                    """,
                    (status, run_id, row_count, error_message, city, dataset_type, snapshot_date),
                )
            else:
                cur.execute(
                    """
                    UPDATE raw.source_files
                    SET status = %s, error_message = %s
                    WHERE city = %s AND dataset_type = %s AND snapshot_date = %s
                    """,
                    (status, error_message, city, dataset_type, snapshot_date),
                )
        conn.commit()


def get_source_file_status(city: str, dataset_type: str, snapshot_date: date) -> dict | None:
    """Get the status of a source file."""
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, city, dataset_type, snapshot_date, url, status, loaded_at, run_id, row_count
                FROM raw.source_files
                WHERE city = %s AND dataset_type = %s AND snapshot_date = %s
                """,
                (city, dataset_type, snapshot_date),
            )
            row = cur.fetchone()
            if row:
                return {
                    "id": row[0],
                    "city": row[1],
                    "dataset_type": row[2],
                    "snapshot_date": row[3],
                    "url": row[4],
                    "status": row[5],
                    "loaded_at": row[6],
                    "run_id": row[7],
                    "row_count": row[8],
                }
    return None


def load_listings_csv(
    path: Path | str,
    city: str,
    snapshot_date: date,
    dataset_type: str = "listings_summary",
    limit: int | None = None,
) -> dict[str, Any]:
    """Load InsideAirbnb listings CSV into raw schema.
    
    Args:
        path: Path to the listings CSV file.
        city: City name (e.g., 'amsterdam', 'london').
        snapshot_date: Snapshot date from InsideAirbnb.
        dataset_type: Dataset type ('listings_summary' or 'listings_detailed').
        limit: Maximum rows to load (for testing).
    
    Returns:
        Dictionary with run_id, event_count, status.
    """
    path = Path(path)
    
    if not path.exists():
        raise FileNotFoundError(f"Listings file not found: {path}")
    
    # Compute file hash and size
    file_hash = compute_file_hash(path)
    file_size = path.stat().st_size
    
    # Register source file
    source_url = f"https://data.insideairbnb.com/{city}"
    register_source_file(
        city=city,
        dataset_type=dataset_type,
        snapshot_date=snapshot_date,
        url=source_url,
        file_path=str(path.absolute()),
        sha256=file_hash,
        file_size_bytes=file_size,
        status="loading",
    )
    
    # Create ingestion run
    run_id = create_ingestion_run(
        domain="insideairbnb",
        entity_type=dataset_type,
        filter_profile=f"insideairbnb:{city}:{snapshot_date}:{dataset_type}",
        metadata={
            "city": city,
            "snapshot_date": str(snapshot_date),
            "dataset_type": dataset_type,
            "file_path": str(path),
            "file_hash": file_hash,
        },
    )
    
    logger.info(f"Loading listings from {path} for {city}/{snapshot_date}")
    
    event_count = 0
    errors = []
    
    try:
        # Handle gzipped files (detailed listings come as .csv.gz)
        if str(path).endswith('.gz'):
            file_handle = gzip.open(path, "rt", encoding="utf-8")
        else:
            file_handle = open(path, "r", encoding="utf-8")
        
        with file_handle as f:
            reader = csv.DictReader(f)
            
            for i, row in enumerate(reader):
                if limit and i >= limit:
                    break
                
                try:
                    # Extract listing_id
                    listing_id = row.get("id", "")
                    
                    # Build payload with city and snapshot metadata
                    payload = {
                        **row,
                        "_city": city,
                        "_snapshot_date": str(snapshot_date),
                        "_dataset_type": dataset_type,
                    }
                    
                    # Clean numeric fields
                    for field in ["price", "latitude", "longitude", "minimum_nights", 
                                  "number_of_reviews", "availability_365"]:
                        if field in payload and payload[field]:
                            try:
                                payload[field] = float(str(payload[field]).replace("$", "").replace(",", ""))
                            except (ValueError, TypeError):
                                pass
                    
                    # Insert raw event
                    insert_raw_event(
                        run_id=run_id,
                        source_url=f"{source_url}/{dataset_type}.csv",
                        domain="insideairbnb",
                        entity_type=dataset_type,
                        listing_id=listing_id,
                        payload=payload,
                    )
                    
                    event_count += 1
                    
                except Exception as e:
                    logger.warning(f"Error processing row {i}: {e}")
                    errors.append(f"Row {i}: {str(e)}")
        
        # Complete the run
        complete_ingestion_run(
            run_id=run_id,
            status="completed",
            event_count=event_count,
            error_message="; ".join(errors[:5]) if errors else None,
        )
        
        # Update source file status
        update_source_file_status(
            city=city,
            dataset_type=dataset_type,
            snapshot_date=snapshot_date,
            status="loaded",
            run_id=run_id,
            row_count=event_count,
        )
        
        logger.info(f"Loaded {event_count} listings for {city}/{snapshot_date}")
        
        return {
            "run_id": run_id,
            "event_count": event_count,
            "city": city,
            "snapshot_date": str(snapshot_date),
            "status": "completed",
            "errors": errors,
        }
        
    except Exception as e:
        # Mark run as failed
        complete_ingestion_run(
            run_id=run_id,
            status="failed",
            event_count=event_count,
            error_message=str(e),
        )
        
        # Update source file status
        update_source_file_status(
            city=city,
            dataset_type=dataset_type,
            snapshot_date=snapshot_date,
            status="failed",
            error_message=str(e),
        )
        
        raise


def list_source_files(city: str | None = None, status: str | None = None) -> list[dict]:
    """List registered source files."""
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            query = """
                SELECT id, city, dataset_type, snapshot_date, status, row_count, loaded_at
                FROM raw.source_files
                WHERE 1=1
            """
            params = []
            
            if city:
                query += " AND city = %s"
                params.append(city)
            if status:
                query += " AND status = %s"
                params.append(status)
            
            query += " ORDER BY snapshot_date DESC, city"
            
            cur.execute(query, params)
            rows = cur.fetchall()
            
            return [
                {
                    "id": row[0],
                    "city": row[1],
                    "dataset_type": row[2],
                    "snapshot_date": row[3],
                    "status": row[4],
                    "row_count": row[5],
                    "loaded_at": row[6],
                }
                for row in rows
            ]


def load_manifest(path: Path | str | None = None) -> dict:
    """Load and parse the InsideAirbnb manifest file.
    
    Args:
        path: Path to manifest YAML file. Defaults to config/insideairbnb_manifest.yaml.
    
    Returns:
        Parsed manifest dictionary.
    """
    if path is None:
        path = DEFAULT_MANIFEST_PATH
    path = Path(path)
    
    if not path.exists():
        raise FileNotFoundError(f"Manifest file not found: {path}")
    
    with open(path, "r", encoding="utf-8") as f:
        manifest = yaml.safe_load(f)
    
    logger.info(f"Loaded manifest from {path}")
    return manifest


def get_manifest_snapshots(manifest: dict, city: str | None = None) -> list[dict]:
    """Extract snapshot entries from manifest.
    
    Args:
        manifest: Parsed manifest dictionary.
        city: Optional city filter.
    
    Returns:
        List of snapshot entries with city, date, type, url.
    """
    snapshots = []
    cities_data = manifest.get("cities", {})
    
    for city_name, city_info in cities_data.items():
        if city and city_name != city:
            continue
        
        for snapshot in city_info.get("snapshots", []):
            snapshots.append({
                "city": city_name,
                "country": city_info.get("country", ""),
                "snapshot_date": snapshot.get("date"),
                "dataset_type": snapshot.get("dataset_type", "listings_summary"),
                "url": snapshot.get("url", ""),
                "has_fixture": snapshot.get("has_fixture", False),
            })
    
    return snapshots


def detect_new_snapshots(
    manifest_path: Path | str | None = None,
    city: str | None = None,
) -> dict[str, Any]:
    """Detect snapshots in manifest that are not yet loaded.
    
    Compares manifest entries against raw.source_files registry.
    
    Args:
        manifest_path: Path to manifest file.
        city: Optional city filter.
    
    Returns:
        Dictionary with new_snapshots, loaded_snapshots, total counts.
    """
    # Load manifest
    manifest = load_manifest(manifest_path)
    manifest_snapshots = get_manifest_snapshots(manifest, city)
    
    # Get loaded snapshots from registry
    loaded_sources = list_source_files(city=city, status="loaded")
    loaded_keys = {
        (src["city"], str(src["snapshot_date"]), src["dataset_type"])
        for src in loaded_sources
    }
    
    # Compare
    new_snapshots = []
    already_loaded = []
    
    for snap in manifest_snapshots:
        key = (snap["city"], snap["snapshot_date"], snap["dataset_type"])
        if key in loaded_keys:
            already_loaded.append(snap)
        else:
            new_snapshots.append(snap)
    
    logger.info(
        f"Detection complete: {len(new_snapshots)} new, "
        f"{len(already_loaded)} loaded, {len(manifest_snapshots)} total"
    )
    
    return {
        "new_snapshots": new_snapshots,
        "loaded_snapshots": already_loaded,
        "total_in_manifest": len(manifest_snapshots),
        "new_count": len(new_snapshots),
        "loaded_count": len(already_loaded),
    }


def download_snapshot(
    url: str,
    city: str,
    snapshot_date: date,
    dataset_type: str = "listings_summary",
    data_dir: Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Download a snapshot file from InsideAirbnb.
    
    Args:
        url: URL to download from.
        city: City name.
        snapshot_date: Snapshot date.
        dataset_type: Type of dataset (listings_summary, listings, calendar, reviews).
        data_dir: Directory to save files. Defaults to data/insideairbnb/raw/.
        force: Force re-download even if file exists with same hash.
    
    Returns:
        Dictionary with local_path, sha256, file_size, status.
    """
    if data_dir is None:
        data_dir = DEFAULT_DATA_DIR
    
    data_dir = Path(data_dir)
    
    # Create directory structure: data/insideairbnb/raw/<city>/<snapshot_date>/
    snapshot_dir = data_dir / city / str(snapshot_date)
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine filename based on dataset type
    if dataset_type == "listings_summary":
        filename = "listings_summary.csv"
    elif dataset_type == "listings_detailed":
        filename = "listings_detailed.csv.gz"
    elif dataset_type == "listings":
        filename = "listings.csv"
    elif dataset_type == "calendar":
        filename = "calendar.csv.gz"
    elif dataset_type == "reviews":
        filename = "reviews.csv"
    else:
        filename = f"{dataset_type}.csv"
    
    local_path = snapshot_dir / filename
    
    # Check if already downloaded with same URL
    existing_status = get_source_file_status(city, dataset_type, snapshot_date)
    if existing_status and existing_status.get("status") == "loaded" and not force:
        logger.info(f"Snapshot already loaded: {city}/{snapshot_date}/{dataset_type}")
        return {
            "local_path": str(local_path),
            "sha256": existing_status.get("sha256"),
            "file_size": existing_status.get("file_size_bytes"),
            "status": "already_loaded",
            "skipped": True,
        }
    
    # Check if file exists locally
    if local_path.exists() and not force:
        file_hash = compute_file_hash(local_path)
        file_size = local_path.stat().st_size
        logger.info(f"File already exists: {local_path} ({file_size} bytes)")
        return {
            "local_path": str(local_path),
            "sha256": file_hash,
            "file_size": file_size,
            "status": "exists",
            "skipped": True,
        }
    
    # Download the file
    logger.info(f"Downloading: {url}")
    logger.info(f"  -> {local_path}")
    
    try:
        # Add User-Agent header to be polite
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "ListingIntelligencePlatform/1.0 (Portfolio Project; https://github.com)"
            }
        )
        
        with urllib.request.urlopen(request, timeout=120) as response:
            content = response.read()
        
        # Write to file
        with open(local_path, "wb") as f:
            f.write(content)
        
        # Compute hash and size
        file_hash = compute_file_hash(local_path)
        file_size = local_path.stat().st_size
        
        # Register in source_files
        register_source_file(
            city=city,
            dataset_type=dataset_type,
            snapshot_date=snapshot_date,
            url=url,
            file_path=str(local_path),
            sha256=file_hash,
            file_size_bytes=file_size,
            status="downloaded",
        )
        
        logger.info(f"Downloaded successfully: {file_size} bytes, hash={file_hash[:12]}...")
        
        return {
            "local_path": str(local_path),
            "sha256": file_hash,
            "file_size": file_size,
            "status": "downloaded",
            "skipped": False,
        }
        
    except urllib.error.HTTPError as e:
        logger.error(f"HTTP error downloading {url}: {e.code} {e.reason}")
        raise
    except urllib.error.URLError as e:
        logger.error(f"URL error downloading {url}: {e.reason}")
        raise
    except Exception as e:
        logger.error(f"Error downloading {url}: {e}")
        raise


def fetch_and_load_snapshot(
    city: str,
    snapshot_date: date | str,
    dataset_type: str = "listings_summary",
    manifest_path: Path | str | None = None,
    data_dir: Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Fetch a snapshot from InsideAirbnb and load it into the database.
    
    This is the main "sync" function that:
    1. Looks up URL in manifest
    2. Downloads file to gitignored data directory
    3. Loads into raw.raw_events
    4. Updates source_files registry
    
    Args:
        city: City name (e.g., 'amsterdam').
        snapshot_date: Snapshot date (YYYY-MM-DD string or date object).
        dataset_type: Dataset type (default: listings_summary).
        manifest_path: Path to manifest YAML.
        data_dir: Directory for downloaded files.
        force: Force re-download and re-load.
    
    Returns:
        Dictionary with download and load results.
    """
    # Parse date if string
    if isinstance(snapshot_date, str):
        snapshot_date = datetime.strptime(snapshot_date, "%Y-%m-%d").date()
    
    # Load manifest and find URL
    manifest = load_manifest(manifest_path)
    manifest_snapshots = get_manifest_snapshots(manifest, city=city)
    
    # Find matching snapshot
    matching = [
        s for s in manifest_snapshots
        if s["snapshot_date"] == str(snapshot_date) and s["dataset_type"] == dataset_type
    ]
    
    if not matching:
        raise ValueError(
            f"Snapshot not found in manifest: {city}/{snapshot_date}/{dataset_type}. "
            f"Check config/insideairbnb_manifest.yaml"
        )
    
    snapshot_info = matching[0]
    url = snapshot_info["url"]
    
    # Check if already loaded
    existing = get_source_file_status(city, dataset_type, snapshot_date)
    if existing and existing.get("status") == "loaded" and not force:
        logger.info(f"Already loaded: {city}/{snapshot_date} ({existing.get('row_count')} rows)")
        return {
            "city": city,
            "snapshot_date": str(snapshot_date),
            "dataset_type": dataset_type,
            "status": "already_loaded",
            "row_count": existing.get("row_count"),
            "skipped": True,
        }
    
    # Download
    download_result = download_snapshot(
        url=url,
        city=city,
        snapshot_date=snapshot_date,
        dataset_type=dataset_type,
        data_dir=data_dir,
        force=force,
    )
    
    local_path = download_result["local_path"]
    
    # Load into database
    load_result = load_listings_csv(
        path=local_path,
        city=city,
        snapshot_date=snapshot_date,
        dataset_type=dataset_type,
    )
    
    return {
        "city": city,
        "snapshot_date": str(snapshot_date),
        "dataset_type": dataset_type,
        "url": url,
        "local_path": local_path,
        "sha256": download_result["sha256"],
        "file_size": download_result["file_size"],
        "run_id": load_result["run_id"],
        "event_count": load_result["event_count"],
        "status": "loaded",
        "skipped": False,
    }


def get_manifest_url(
    city: str,
    snapshot_date: date | str,
    dataset_type: str = "listings_summary",
    manifest_path: Path | str | None = None,
) -> str | None:
    """Get URL for a snapshot from the manifest.
    
    Returns None if not found.
    """
    if isinstance(snapshot_date, str):
        snapshot_date_str = snapshot_date
    else:
        snapshot_date_str = str(snapshot_date)
    
    manifest = load_manifest(manifest_path)
    snapshots = get_manifest_snapshots(manifest, city=city)
    
    for snap in snapshots:
        if snap["snapshot_date"] == snapshot_date_str and snap["dataset_type"] == dataset_type:
            return snap["url"]
    
    return None
