"""
Database queries and connection helpers for MVP analysis.
"""

import psycopg2
from psycopg2.extras import RealDictCursor

# Database configuration
import os

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5433")),
    "dbname": os.getenv("POSTGRES_DB", "cmi"),
    "user": os.getenv("POSTGRES_USER", "cmi"),
    "password": os.getenv("POSTGRES_PASSWORD", "cmi_dev_password"),
}


# MVP scope
MVP_SNAPSHOTS = ['2023-12-12', '2024-03-11', '2024-06-10']
SNAPSHOT_LABELS = ['Dec 2023', 'Mar 2024', 'Jun 2024']
CITY = 'amsterdam'


def get_connection():
    """Get database connection."""
    return psycopg2.connect(**DB_CONFIG)


# =============================================================================
# SUMMARY QUERIES
# =============================================================================

QUERY_MARKET_OVERVIEW = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        COUNT(*) as listing_count,
        COUNT(DISTINCT (re.payload->>'host_id')) as host_count,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (NULLIF(re.payload->>'price', ''))::numeric) as median_price,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY (NULLIF(re.payload->>'price', ''))::numeric) as p75_price,
        AVG((NULLIF(re.payload->>'price', ''))::numeric) as mean_price,
        SUM(CASE WHEN re.payload->>'room_type' = 'Entire home/apt' THEN 1 ELSE 0 END)::float / COUNT(*) * 100 as entire_home_pct
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_summary'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
    GROUP BY (re.payload->>'_snapshot_date')::date
    ORDER BY snapshot_date
"""

QUERY_LISTING_IDS = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        re.listing_id
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_summary'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
"""

QUERY_PRICE_DATA = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        re.payload->>'room_type' as room_type,
        (NULLIF(re.payload->>'price', ''))::numeric as price
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_summary'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
      AND (NULLIF(re.payload->>'price', ''))::numeric IS NOT NULL
      AND (NULLIF(re.payload->>'price', ''))::numeric > 0
"""

QUERY_NEIGHBORHOOD_STATS = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        re.payload->>'neighbourhood' as neighbourhood,
        COUNT(*) as listing_count,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (NULLIF(re.payload->>'price', ''))::numeric) as median_price
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_summary'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
    GROUP BY (re.payload->>'_snapshot_date')::date, re.payload->>'neighbourhood'
    ORDER BY snapshot_date, listing_count DESC
"""

# =============================================================================
# DETAILED QUERIES
# =============================================================================

QUERY_AVAILABILITY = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        (NULLIF(re.payload->>'availability_365', ''))::numeric::integer as availability_365
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_detailed'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
      AND (NULLIF(re.payload->>'availability_365', ''))::numeric IS NOT NULL
"""

QUERY_MINIMUM_NIGHTS = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        (NULLIF(re.payload->>'minimum_nights', ''))::numeric::integer as minimum_nights
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_detailed'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
      AND (NULLIF(re.payload->>'minimum_nights', ''))::numeric IS NOT NULL
      AND (NULLIF(re.payload->>'minimum_nights', ''))::numeric < 365
"""

QUERY_REVIEW_SCORES = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        (NULLIF(re.payload->>'review_scores_rating', ''))::numeric as review_score,
        (NULLIF(re.payload->>'number_of_reviews', ''))::numeric::integer as num_reviews
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_detailed'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
"""

QUERY_HOST_LISTINGS = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        re.payload->>'host_id' as host_id,
        COALESCE(
            (NULLIF(re.payload->>'calculated_host_listings_count', ''))::numeric::integer,
            (NULLIF(re.payload->>'host_listings_count', ''))::numeric::integer,
            1
        ) as host_listings_count
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_detailed'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
"""

# =============================================================================
# COMBINED QUERIES
# =============================================================================

QUERY_DETAILED_IDS = """
    SELECT 
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        re.listing_id
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type = 'listings_detailed'
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
"""

QUERY_PRICE_COMPARISON = """
    SELECT 
        ir.entity_type as dataset_type,
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (NULLIF(re.payload->>'price', ''))::numeric) as median_price,
        COUNT(*) as count
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND ir.entity_type IN ('listings_summary', 'listings_detailed')
      AND (re.payload->>'_city') = %s
      AND (re.payload->>'_snapshot_date')::date = ANY(%s::date[])
      AND (NULLIF(re.payload->>'price', ''))::numeric IS NOT NULL
      AND (NULLIF(re.payload->>'price', ''))::numeric > 0
    GROUP BY ir.entity_type, (re.payload->>'_snapshot_date')::date
    ORDER BY snapshot_date, dataset_type
"""

# =============================================================================
# SANITY CHECK QUERY
# =============================================================================

QUERY_SANITY_COUNTS = """
    SELECT 
        ir.entity_type as dataset_type,
        (re.payload->>'_snapshot_date')::date as snapshot_date,
        COUNT(*) as listing_count
    FROM raw.raw_events re
    JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
    WHERE ir.domain = 'insideairbnb'
      AND (re.payload->>'_city') = %s
      AND ir.entity_type IN ('listings_summary', 'listings_detailed')
    GROUP BY ir.entity_type, (re.payload->>'_snapshot_date')::date
    ORDER BY ir.entity_type, snapshot_date
"""
