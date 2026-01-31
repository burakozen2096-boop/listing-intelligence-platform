"""Query engine for CLI-based analytics."""

import csv
import io
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from cmi.db.connect import get_connection_context

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Result of a query with data and metadata."""
    
    columns: list[str]
    rows: list[tuple]
    row_count: int
    query_time_ms: float
    
    def to_dicts(self) -> list[dict[str, Any]]:
        """Convert rows to list of dictionaries."""
        return [dict(zip(self.columns, row)) for row in self.rows]
    
    def to_csv(self) -> str:
        """Export as CSV string."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(self.columns)
        for row in self.rows:
            # Convert non-serializable types
            cleaned = []
            for val in row:
                if isinstance(val, (datetime, date)):
                    cleaned.append(val.isoformat())
                elif val is None:
                    cleaned.append("")
                else:
                    cleaned.append(val)
            writer.writerow(cleaned)
        return output.getvalue()
    
    def to_markdown(self) -> str:
        """Export as Markdown table."""
        if not self.rows:
            return "No results."
        
        # Header
        lines = ["| " + " | ".join(self.columns) + " |"]
        lines.append("| " + " | ".join(["---"] * len(self.columns)) + " |")
        
        # Rows
        for row in self.rows:
            formatted = []
            for val in row:
                if isinstance(val, float):
                    formatted.append(f"{val:,.2f}")
                elif isinstance(val, int):
                    formatted.append(f"{val:,}")
                elif isinstance(val, (datetime, date)):
                    formatted.append(val.isoformat()[:10])
                elif val is None:
                    formatted.append("-")
                else:
                    formatted.append(str(val))
            lines.append("| " + " | ".join(formatted) + " |")
        
        return "\n".join(lines)


class QueryEngine:
    """Execute parameterized queries against the database."""
    
    def market_summary(
        self,
        district: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        profile: str | None = None,
    ) -> QueryResult:
        """Get market summary statistics.
        
        Args:
            district: Filter by district name.
            date_from: Start date for filtering.
            date_to: End date for filtering.
            profile: Filter by ingestion profile.
        """
        query = """
            SELECT 
                COALESCE(e.payload->>'district', 'Unknown') as district,
                COUNT(*) as listing_count,
                ROUND(AVG((e.payload->>'price')::numeric), 0) as avg_price,
                ROUND(AVG((e.payload->>'area_m2')::numeric), 1) as avg_area_m2,
                ROUND(AVG(
                    CASE WHEN (e.payload->>'area_m2')::numeric > 0 
                    THEN (e.payload->>'price')::numeric / (e.payload->>'area_m2')::numeric 
                    ELSE NULL END
                ), 0) as avg_price_per_m2,
                MIN((e.payload->>'price')::numeric) as min_price,
                MAX((e.payload->>'price')::numeric) as max_price
            FROM raw.raw_events e
            JOIN raw.ingestion_runs r ON e.run_id = r.run_id
            WHERE r.status = 'completed'
              AND e.payload->>'price' IS NOT NULL
        """
        params: list[Any] = []
        
        if district:
            query += " AND e.payload->>'district' ILIKE %s"
            params.append(f"%{district}%")
        
        if date_from:
            query += " AND e.fetched_at >= %s"
            params.append(date_from)
        
        if date_to:
            query += " AND e.fetched_at <= %s"
            params.append(date_to)
        
        if profile:
            query += " AND r.filter_profile = %s"
            params.append(profile)
        
        query += """
            GROUP BY COALESCE(e.payload->>'district', 'Unknown')
            ORDER BY listing_count DESC
        """
        
        return self._execute(query, params)
    
    def listings(
        self,
        district: str | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
        min_area: int | None = None,
        max_area: int | None = None,
        rooms: int | None = None,
        limit: int = 20,
    ) -> QueryResult:
        """Query individual listings.
        
        Args:
            district: Filter by district.
            min_price: Minimum price.
            max_price: Maximum price.
            min_area: Minimum area in m².
            max_area: Maximum area in m².
            rooms: Number of rooms.
            limit: Max results to return.
        """
        query = """
            SELECT 
                e.listing_id,
                e.payload->>'title' as title,
                (e.payload->>'price')::numeric as price,
                (e.payload->>'area_m2')::numeric as area_m2,
                e.payload->>'room_count' as rooms,
                e.payload->>'district' as district,
                e.payload->>'neighborhood' as neighborhood,
                e.fetched_at::date as fetched_date
            FROM raw.raw_events e
            JOIN raw.ingestion_runs r ON e.run_id = r.run_id
            WHERE r.status = 'completed'
        """
        params: list[Any] = []
        
        if district:
            query += " AND e.payload->>'district' ILIKE %s"
            params.append(f"%{district}%")
        
        if min_price:
            query += " AND (e.payload->>'price')::numeric >= %s"
            params.append(min_price)
        
        if max_price:
            query += " AND (e.payload->>'price')::numeric <= %s"
            params.append(max_price)
        
        if min_area:
            query += " AND (e.payload->>'area_m2')::numeric >= %s"
            params.append(min_area)
        
        if max_area:
            query += " AND (e.payload->>'area_m2')::numeric <= %s"
            params.append(max_area)
        
        if rooms:
            query += " AND (e.payload->>'room_count')::int = %s"
            params.append(rooms)
        
        query += " ORDER BY e.fetched_at DESC LIMIT %s"
        params.append(limit)
        
        return self._execute(query, params)
    
    def run_summary(self, limit: int = 10) -> QueryResult:
        """Get summary of recent ingestion runs."""
        query = """
            SELECT 
                run_id,
                domain,
                filter_profile as profile,
                status,
                event_count as listings,
                started_at,
                EXTRACT(EPOCH FROM (completed_at - started_at))::int as duration_sec
            FROM raw.ingestion_runs
            ORDER BY started_at DESC
            LIMIT %s
        """
        return self._execute(query, [limit])
    
    def price_distribution(
        self,
        district: str | None = None,
        buckets: int = 10,
    ) -> QueryResult:
        """Get price distribution histogram."""
        query = """
            WITH prices AS (
                SELECT 
                    (e.payload->>'price')::numeric as price
                FROM raw.raw_events e
                JOIN raw.ingestion_runs r ON e.run_id = r.run_id
                WHERE r.status = 'completed'
                  AND e.payload->>'price' IS NOT NULL
        """
        params: list[Any] = []
        
        if district:
            query += " AND e.payload->>'district' ILIKE %s"
            params.append(f"%{district}%")
        
        query += """
            ),
            stats AS (
                SELECT 
                    MIN(price) as min_p,
                    MAX(price) as max_p,
                    (MAX(price) - MIN(price)) / %s as bucket_size
                FROM prices
            )
            SELECT 
                FLOOR((p.price - s.min_p) / NULLIF(s.bucket_size, 0)) as bucket,
                s.min_p + FLOOR((p.price - s.min_p) / NULLIF(s.bucket_size, 0)) * s.bucket_size as range_start,
                s.min_p + (FLOOR((p.price - s.min_p) / NULLIF(s.bucket_size, 0)) + 1) * s.bucket_size as range_end,
                COUNT(*) as count
            FROM prices p, stats s
            GROUP BY bucket, range_start, range_end
            ORDER BY bucket
        """
        params.append(buckets)
        
        return self._execute(query, params)
    
    def _execute(self, query: str, params: list[Any]) -> QueryResult:
        """Execute query and return result."""
        import time
        start = time.time()
        
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                
                # Get column names
                columns = [desc[0] for desc in cur.description] if cur.description else []
                rows = cur.fetchall()
        
        elapsed_ms = (time.time() - start) * 1000
        
        return QueryResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            query_time_ms=round(elapsed_ms, 2),
        )
