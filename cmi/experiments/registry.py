"""Experiment registry for tracking ingestion runs."""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from cmi.db.connect import get_connection_context

logger = logging.getLogger(__name__)


@dataclass
class ExperimentRun:
    """Represents an experiment/ingestion run with full metadata."""
    
    run_id: str
    run_type: str  # demo | profile | randomized
    profile_name: str | None
    random_seed: int | None
    domain: str
    entity_type: str
    status: str
    started_at: datetime
    completed_at: datetime | None = None
    
    # Effective parameters used
    effective_params: dict = field(default_factory=dict)
    
    # Metrics
    total_requests: int = 0
    total_listings_fetched: int = 0
    cache_hit_count: int = 0
    cache_miss_count: int = 0
    
    # Error info
    error_summary: str | None = None
    
    @property
    def cache_hit_ratio(self) -> float:
        """Calculate cache hit ratio."""
        total = self.cache_hit_count + self.cache_miss_count
        if total == 0:
            return 0.0
        return self.cache_hit_count / total
    
    @property
    def duration_seconds(self) -> float | None:
        """Calculate run duration in seconds."""
        if self.completed_at is None:
            return None
        return (self.completed_at - self.started_at).total_seconds()
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "run_id": self.run_id,
            "run_type": self.run_type,
            "profile_name": self.profile_name,
            "random_seed": self.random_seed,
            "domain": self.domain,
            "entity_type": self.entity_type,
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "effective_params": self.effective_params,
            "total_requests": self.total_requests,
            "total_listings_fetched": self.total_listings_fetched,
            "cache_hit_count": self.cache_hit_count,
            "cache_miss_count": self.cache_miss_count,
            "cache_hit_ratio": round(self.cache_hit_ratio, 3),
            "duration_seconds": self.duration_seconds,
            "error_summary": self.error_summary,
        }


class ExperimentRegistry:
    """Registry for tracking and querying experiment runs."""
    
    def get_run(self, run_id: str) -> ExperimentRun | None:
        """Get a specific run by ID."""
        query = """
            SELECT 
                run_id, domain, entity_type, filter_profile,
                status, started_at, completed_at, event_count,
                metadata, error_message
            FROM raw.ingestion_runs
            WHERE run_id = %s
        """
        
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (run_id,))
                row = cur.fetchone()
                
                if not row:
                    return None
                
                metadata = row[8] if row[8] else {}
                if isinstance(metadata, str):
                    metadata = json.loads(metadata)
                
                return ExperimentRun(
                    run_id=str(row[0]),
                    run_type=metadata.get("run_type", "profile"),
                    profile_name=row[3],
                    random_seed=metadata.get("random_seed"),
                    domain=row[1] or "unknown",
                    entity_type=row[2] or "unknown",
                    status=row[4] or "unknown",
                    started_at=row[5],
                    completed_at=row[6],
                    effective_params=metadata.get("effective_params", {}),
                    total_requests=metadata.get("total_requests", 0),
                    total_listings_fetched=row[7] or 0,
                    cache_hit_count=metadata.get("cache_hit_count", 0),
                    cache_miss_count=metadata.get("cache_miss_count", 0),
                    error_summary=row[9],
                )
    
    def list_runs(
        self,
        limit: int = 20,
        run_type: str | None = None,
        profile: str | None = None,
        status: str | None = None,
    ) -> list[ExperimentRun]:
        """List recent runs with optional filters."""
        query = """
            SELECT 
                run_id, domain, entity_type, filter_profile,
                status, started_at, completed_at, event_count,
                metadata, error_message
            FROM raw.ingestion_runs
            WHERE 1=1
        """
        params: list[Any] = []
        
        if profile:
            query += " AND filter_profile = %s"
            params.append(profile)
        
        if status:
            query += " AND status = %s"
            params.append(status)
        
        query += " ORDER BY started_at DESC LIMIT %s"
        params.append(limit)
        
        runs = []
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                for row in cur.fetchall():
                    metadata = row[8] if row[8] else {}
                    if isinstance(metadata, str):
                        metadata = json.loads(metadata)
                    
                    run = ExperimentRun(
                        run_id=str(row[0]),
                        run_type=metadata.get("run_type", "profile"),
                        profile_name=row[3],
                        random_seed=metadata.get("random_seed"),
                        domain=row[1] or "unknown",
                        entity_type=row[2] or "unknown",
                        status=row[4] or "unknown",
                        started_at=row[5],
                        completed_at=row[6],
                        effective_params=metadata.get("effective_params", {}),
                        total_requests=metadata.get("total_requests", 0),
                        total_listings_fetched=row[7] or 0,
                        cache_hit_count=metadata.get("cache_hit_count", 0),
                        cache_miss_count=metadata.get("cache_miss_count", 0),
                        error_summary=row[9],
                    )
                    
                    # Filter by run_type if specified
                    if run_type and run.run_type != run_type:
                        continue
                    
                    runs.append(run)
        
        return runs
    
    def compare_runs(self, run_id_1: str, run_id_2: str) -> dict[str, Any]:
        """Compare two runs and return differences."""
        run1 = self.get_run(run_id_1)
        run2 = self.get_run(run_id_2)
        
        if not run1 or not run2:
            return {"error": "One or both runs not found"}
        
        return {
            "run_1": {
                "run_id": run1.run_id,
                "profile": run1.profile_name,
                "status": run1.status,
                "listings": run1.total_listings_fetched,
                "duration": run1.duration_seconds,
            },
            "run_2": {
                "run_id": run2.run_id,
                "profile": run2.profile_name,
                "status": run2.status,
                "listings": run2.total_listings_fetched,
                "duration": run2.duration_seconds,
            },
            "diff": {
                "listings_delta": run2.total_listings_fetched - run1.total_listings_fetched,
                "same_profile": run1.profile_name == run2.profile_name,
                "both_successful": run1.status == "completed" and run2.status == "completed",
            },
        }
