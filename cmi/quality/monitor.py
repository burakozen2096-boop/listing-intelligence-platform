"""Data quality monitoring for ingestion runs."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from cmi.db.connect import get_connection_context


@dataclass
class QualityReport:
    """Quality metrics for a single ingestion run."""
    
    run_id: UUID
    run_date: datetime
    domain: str
    entity_type: str
    total_events: int
    unique_listings: int
    
    # Null rates (0-1 scale)
    null_rate_price: float = 0.0
    null_rate_area: float = 0.0
    null_rate_district: float = 0.0
    
    # Invalid rates
    invalid_rate_price: float = 0.0
    
    # Duplication
    uniqueness_rate: float = 1.0
    
    # Overall score (0-100)
    quality_score: float = 100.0
    
    # Thresholds
    thresholds: dict = field(default_factory=lambda: {
        "null_rate_price": 0.10,
        "null_rate_area": 0.20,
        "null_rate_district": 0.15,
        "invalid_rate_price": 0.05,
        "uniqueness_rate": 0.95,
        "quality_score": 70.0,
    })
    
    @property
    def is_passing(self) -> bool:
        """Check if quality meets all thresholds."""
        return (
            self.null_rate_price <= self.thresholds["null_rate_price"] and
            self.null_rate_area <= self.thresholds["null_rate_area"] and
            self.null_rate_district <= self.thresholds["null_rate_district"] and
            self.invalid_rate_price <= self.thresholds["invalid_rate_price"] and
            self.uniqueness_rate >= self.thresholds["uniqueness_rate"] and
            self.quality_score >= self.thresholds["quality_score"]
        )
    
    @property
    def issues(self) -> list[str]:
        """List quality issues that exceed thresholds."""
        issues = []
        if self.null_rate_price > self.thresholds["null_rate_price"]:
            issues.append(f"High null rate for price: {self.null_rate_price:.1%}")
        if self.null_rate_area > self.thresholds["null_rate_area"]:
            issues.append(f"High null rate for area: {self.null_rate_area:.1%}")
        if self.null_rate_district > self.thresholds["null_rate_district"]:
            issues.append(f"High null rate for district: {self.null_rate_district:.1%}")
        if self.invalid_rate_price > self.thresholds["invalid_rate_price"]:
            issues.append(f"High invalid price rate: {self.invalid_rate_price:.1%}")
        if self.uniqueness_rate < self.thresholds["uniqueness_rate"]:
            issues.append(f"Low uniqueness rate: {self.uniqueness_rate:.1%}")
        if self.quality_score < self.thresholds["quality_score"]:
            issues.append(f"Low quality score: {self.quality_score:.1f}")
        return issues
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "run_id": str(self.run_id),
            "run_date": self.run_date.isoformat(),
            "domain": self.domain,
            "entity_type": self.entity_type,
            "total_events": self.total_events,
            "unique_listings": self.unique_listings,
            "null_rate_price": self.null_rate_price,
            "null_rate_area": self.null_rate_area,
            "null_rate_district": self.null_rate_district,
            "invalid_rate_price": self.invalid_rate_price,
            "uniqueness_rate": self.uniqueness_rate,
            "quality_score": self.quality_score,
            "is_passing": self.is_passing,
            "issues": self.issues,
        }


class DataQualityMonitor:
    """Monitor data quality for ingestion runs."""
    
    def analyze_run(self, run_id: UUID) -> QualityReport | None:
        """Analyze quality metrics for a specific run."""
        query = """
            SELECT 
                r.run_id,
                r.started_at as run_date,
                r.domain,
                r.entity_type,
                COUNT(e.event_id) as total_events,
                COUNT(DISTINCT e.listing_id) as unique_listings,
                COUNT(CASE WHEN e.payload->>'price' IS NULL THEN 1 END)::float / 
                    NULLIF(COUNT(e.event_id), 0) as null_rate_price,
                COUNT(CASE WHEN e.payload->>'area_m2' IS NULL THEN 1 END)::float / 
                    NULLIF(COUNT(e.event_id), 0) as null_rate_area,
                COUNT(CASE WHEN e.payload->>'district' IS NULL THEN 1 END)::float / 
                    NULLIF(COUNT(e.event_id), 0) as null_rate_district,
                COUNT(CASE WHEN (e.payload->>'price')::numeric <= 0 THEN 1 END)::float / 
                    NULLIF(COUNT(e.event_id), 0) as invalid_rate_price,
                COUNT(DISTINCT e.listing_id)::float / 
                    NULLIF(COUNT(e.event_id), 0) as uniqueness_rate
            FROM raw.ingestion_runs r
            LEFT JOIN raw.raw_events e ON r.run_id = e.run_id
            WHERE r.run_id = %s
            GROUP BY r.run_id, r.started_at, r.domain, r.entity_type
        """
        
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(run_id),))
                row = cur.fetchone()
                
                if not row:
                    return None
                
                # Calculate quality score
                null_price = row[6] or 0
                null_area = row[7] or 0
                null_district = row[8] or 0
                invalid_price = row[9] or 0
                uniqueness = row[10] or 1
                
                quality_score = 100.0 * (
                    (1 - null_price) * 0.25 +
                    (1 - null_area) * 0.15 +
                    (1 - null_district) * 0.15 +
                    (1 - invalid_price) * 0.20 +
                    uniqueness * 0.25
                )
                
                return QualityReport(
                    run_id=UUID(str(row[0])),
                    run_date=row[1],
                    domain=row[2] or "unknown",
                    entity_type=row[3] or "unknown",
                    total_events=row[4] or 0,
                    unique_listings=row[5] or 0,
                    null_rate_price=null_price,
                    null_rate_area=null_area,
                    null_rate_district=null_district,
                    invalid_rate_price=invalid_price,
                    uniqueness_rate=uniqueness,
                    quality_score=quality_score,
                )
    
    def get_latest_report(self, domain: str = None) -> QualityReport | None:
        """Get quality report for the most recent run."""
        query = """
            SELECT run_id FROM raw.ingestion_runs
            WHERE status = 'completed'
        """
        params = []
        
        if domain:
            query += " AND domain = %s"
            params.append(domain)
        
        query += " ORDER BY started_at DESC LIMIT 1"
        
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                row = cur.fetchone()
                
                if not row:
                    return None
                
                return self.analyze_run(UUID(str(row[0])))
    
    def get_reliability_summary(self) -> list[dict[str, Any]]:
        """Get reliability summary across all sources."""
        query = """
            SELECT 
                domain,
                entity_type,
                COUNT(*) as total_runs,
                AVG(event_count) as avg_events,
                MAX(started_at) as last_run,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END)::float / 
                    COUNT(*) as success_rate
            FROM raw.ingestion_runs
            GROUP BY domain, entity_type
            ORDER BY domain, entity_type
        """
        
        results = []
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                for row in cur.fetchall():
                    results.append({
                        "domain": row[0],
                        "entity_type": row[1],
                        "total_runs": row[2],
                        "avg_events": round(row[3] or 0, 1),
                        "last_run": row[4].isoformat() if row[4] else None,
                        "success_rate": round((row[5] or 0) * 100, 1),
                    })
        
        return results
