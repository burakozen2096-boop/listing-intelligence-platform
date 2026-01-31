"""Base ingestion functionality and demo data."""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from cmi.db.connect import get_connection_context
from cmi.utils.hashing import compute_hash

logger = logging.getLogger(__name__)

# Synthetic demo listings for Phase 0 testing
DEMO_LISTINGS: list[dict[str, Any]] = [
    {
        "listing_id": "DEMO-001",
        "title": "Kadıköy Moda 3+1 Satılık Daire",
        "price": 5500000,
        "currency": "TRY",
        "area_m2": 120,
        "room_count": 4,
        "bathroom_count": 2,
        "floor": 3,
        "total_floors": 5,
        "building_age": 10,
        "heating_type": "doğalgaz",
        "district": "Kadıköy",
        "neighborhood": "Moda",
        "features": ["balkon", "asansör", "otopark"],
    },
    {
        "listing_id": "DEMO-002",
        "title": "Beşiktaş Levent 2+1 Satılık Daire",
        "price": 4200000,
        "currency": "TRY",
        "area_m2": 85,
        "room_count": 3,
        "bathroom_count": 1,
        "floor": 7,
        "total_floors": 12,
        "building_age": 5,
        "heating_type": "merkezi",
        "district": "Beşiktaş",
        "neighborhood": "Levent",
        "features": ["güvenlik", "havuz", "spor salonu"],
    },
    {
        "listing_id": "DEMO-003",
        "title": "Üsküdar Acıbadem 4+1 Satılık Villa",
        "price": 12000000,
        "currency": "TRY",
        "area_m2": 250,
        "room_count": 5,
        "bathroom_count": 3,
        "floor": 1,
        "total_floors": 2,
        "building_age": 3,
        "heating_type": "yerden ısıtma",
        "district": "Üsküdar",
        "neighborhood": "Acıbadem",
        "features": ["bahçe", "garaj", "akıllı ev"],
    },
]


def create_ingestion_run(
    domain: str,
    entity_type: str,
    filter_profile: str | None = None,
    metadata: dict | None = None,
) -> str:
    """Create a new ingestion run record.

    Args:
        domain: Source domain (e.g., "demo", "sahibinden").
        entity_type: Type of entity (e.g., "housing_sale").
        filter_profile: Optional filter profile name.
        metadata: Optional additional metadata.

    Returns:
        The run_id (UUID) of the created run.
    """
    run_id = str(uuid.uuid4())
    metadata = metadata or {}

    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.ingestion_runs 
                    (run_id, domain, entity_type, filter_profile, metadata)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (run_id, domain, entity_type, filter_profile, json.dumps(metadata)),
            )
        conn.commit()

    logger.info(f"Created ingestion run: {run_id}")
    return run_id


def complete_ingestion_run(
    run_id: str,
    status: str = "completed",
    event_count: int = 0,
    error_message: str | None = None,
) -> None:
    """Mark an ingestion run as complete.

    Args:
        run_id: The run ID to update.
        status: Final status ("completed" or "failed").
        event_count: Number of events ingested.
        error_message: Optional error message if failed.
    """
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE raw.ingestion_runs
                SET completed_at = NOW(),
                    status = %s,
                    event_count = %s,
                    error_message = %s
                WHERE run_id = %s
                """,
                (status, event_count, error_message, run_id),
            )
        conn.commit()

    logger.info(f"Completed ingestion run {run_id}: status={status}, events={event_count}")


def insert_raw_event(
    run_id: str,
    source_url: str,
    domain: str,
    entity_type: str,
    payload: dict,
    listing_id: str | None = None,
) -> str:
    """Insert a raw event into the database.

    Args:
        run_id: The ingestion run ID.
        source_url: URL the data came from.
        domain: Source domain.
        entity_type: Type of entity.
        payload: The event payload data.
        listing_id: Optional source listing ID.

    Returns:
        The event_id (UUID) of the inserted event.
    """
    event_id = str(uuid.uuid4())
    payload_hash = compute_hash(payload)
    fetched_at = datetime.now(timezone.utc)

    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.raw_events
                    (run_id, event_id, fetched_at, source_url, payload_hash,
                     domain, entity_type, listing_id, payload)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    run_id,
                    event_id,
                    fetched_at,
                    source_url,
                    payload_hash,
                    domain,
                    entity_type,
                    listing_id,
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
        conn.commit()

    logger.debug(f"Inserted event {event_id} for listing {listing_id}")
    return event_id


def run_demo_ingestion() -> dict[str, Any]:
    """Run demo ingestion with synthetic data.

    Returns:
        Dictionary with run results including run_id and event_count.
    """
    logger.info("Starting demo ingestion")

    domain = "demo"
    entity_type = "housing_sale"
    filter_profile = "demo"

    # Create run
    run_id = create_ingestion_run(
        domain=domain,
        entity_type=entity_type,
        filter_profile=filter_profile,
        metadata={"synthetic": True, "version": "1.0.0"},
    )

    try:
        # Insert demo events
        event_count = 0
        for listing in DEMO_LISTINGS:
            source_url = f"https://demo.example.com/listing/{listing['listing_id']}"
            insert_raw_event(
                run_id=run_id,
                source_url=source_url,
                domain=domain,
                entity_type=entity_type,
                payload=listing,
                listing_id=listing["listing_id"],
            )
            event_count += 1

        # Complete run
        complete_ingestion_run(run_id, status="completed", event_count=event_count)

        logger.info(f"Demo ingestion completed: {event_count} events")
        return {
            "run_id": run_id,
            "status": "completed",
            "event_count": event_count,
            "domain": domain,
            "entity_type": entity_type,
        }

    except Exception as e:
        logger.exception(f"Demo ingestion failed: {e}")
        complete_ingestion_run(run_id, status="failed", error_message=str(e))
        raise
