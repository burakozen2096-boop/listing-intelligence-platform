"""Local dataset ingestion module.

Provides a compliant data path by reading from local JSON/CSV files
and writing to raw.ingestion_runs and raw.raw_events.
"""

import csv
import json
import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

from cmi.ingest.base import create_ingestion_run, complete_ingestion_run, insert_raw_event

logger = logging.getLogger(__name__)


def load_json_dataset(path: Path) -> list[dict]:
    """Load dataset from JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, list):
        return data
    elif isinstance(data, dict) and "listings" in data:
        return data["listings"]
    else:
        raise ValueError(f"Unsupported JSON structure in {path}")


def load_csv_dataset(path: Path) -> list[dict]:
    """Load dataset from CSV file."""
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def run_dataset_ingestion(
    path: str | Path,
    domain: str = "dataset",
    entity_type: str = "housing_sale",
    limit: int | None = None,
) -> dict[str, Any]:
    """Run ingestion from a local dataset file.
    
    Args:
        path: Path to JSON or CSV file.
        domain: Domain name for the ingestion run.
        entity_type: Entity type for the ingestion run.
        limit: Maximum number of records to ingest.
    
    Returns:
        Dictionary with run_id, event_count, domain, entity_type, status.
    """
    path = Path(path)
    
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    
    # Load dataset
    if path.suffix.lower() == ".json":
        records = load_json_dataset(path)
    elif path.suffix.lower() == ".csv":
        records = load_csv_dataset(path)
    else:
        raise ValueError(f"Unsupported file type: {path.suffix}")
    
    logger.info(f"Loaded {len(records)} records from {path}")
    
    # Apply limit
    if limit and limit < len(records):
        records = records[:limit]
        logger.info(f"Limited to {limit} records")
    
    # Create ingestion run
    run_id = create_ingestion_run(
        domain=domain,
        entity_type=entity_type,
        filter_profile=f"dataset:{path.name}",
    )
    
    logger.info(f"Created ingestion run: {run_id}")
    
    event_count = 0
    errors = []
    
    try:
        for record in records:
            try:
                # Extract listing_id or generate one
                listing_id = record.get("listing_id") or record.get("id") or str(uuid4())[:8]
                
                # Build source URL
                source_url = record.get("source_url") or f"file://{path.absolute()}"
                
                # Insert raw event (hash computed internally by insert_raw_event)
                insert_raw_event(
                    run_id=run_id,
                    source_url=source_url,
                    domain=domain,
                    entity_type=entity_type,
                    listing_id=listing_id,
                    payload=record,
                )
                
                event_count += 1
                
            except Exception as e:
                logger.warning(f"Error processing record: {e}")
                errors.append(str(e))
        
        # Complete the run
        complete_ingestion_run(
            run_id=run_id,
            status="completed",
            event_count=event_count,
            error_message="; ".join(errors[:5]) if errors else None,
        )
        
        logger.info(f"Completed ingestion: {event_count} events")
        
        return {
            "run_id": str(run_id),
            "event_count": event_count,
            "domain": domain,
            "entity_type": entity_type,
            "status": "completed",
            "source_file": str(path),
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
        raise
