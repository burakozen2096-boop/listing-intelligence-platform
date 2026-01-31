# Query Performance Guide

> **Purpose**: Educational documentation on PostgreSQL performance optimization for this project.
> **Status**: Post-MVP reference (Phase X: Performance & Cleanup)

---

## Why Queries Are Slow

### 1. JSON Payload Extraction

Every query extracts fields from the `payload` JSONB column:

```sql
-- This is expensive: full table scan + JSON parsing per row
SELECT (re.payload->>'price')::numeric as price
FROM raw.raw_events re
```

**Problem**: PostgreSQL must:
1. Scan every row in `raw_events` (millions of rows)
2. Parse JSON for each row
3. Extract the field
4. Cast to the target type

### 2. Missing Indexes

The `raw.raw_events` table lacks indexes on:
- `(payload->>'_city')` - city filtering
- `(payload->>'_snapshot_date')` - snapshot filtering
- `listing_id` - listing lookups

### 3. Repeated Scans

Analysis queries scan the same table multiple times:
```sql
-- Query 1: Get prices
SELECT ... FROM raw.raw_events WHERE ...
-- Query 2: Get availability  
SELECT ... FROM raw.raw_events WHERE ...
-- Each query = full table scan
```

### 4. Non-Materialized Views

dbt staging models are views, not tables:
```sql
-- stg_insideairbnb_listings_summary is a VIEW
-- Every query re-executes the full transformation
SELECT * FROM staging.stg_insideairbnb_listings_summary
```

---

## How to Measure Performance

### EXPLAIN ANALYZE

```sql
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT 
    (re.payload->>'_snapshot_date')::date as snapshot_date,
    COUNT(*) as listing_count
FROM raw.raw_events re
JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
WHERE ir.domain = 'insideairbnb'
  AND ir.entity_type = 'listings_summary'
GROUP BY (re.payload->>'_snapshot_date')::date;
```

**Key metrics to watch**:
- `Seq Scan` - indicates full table scan (bad for large tables)
- `actual time` - real execution time in ms
- `Buffers: shared hit/read` - cache efficiency

### pg_stat_statements (if enabled)

```sql
-- Top 10 slowest queries by total time
SELECT query, calls, total_exec_time, mean_exec_time
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

---

## Practical Index Strategy

### Recommended Indexes for raw.raw_events

```sql
-- Index for city + snapshot filtering (most common query pattern)
CREATE INDEX idx_raw_events_city_snapshot ON raw.raw_events (
    (payload->>'_city'),
    ((payload->>'_snapshot_date')::date)
);

-- Index for listing_id lookups
CREATE INDEX idx_raw_events_listing_id ON raw.raw_events (listing_id);

-- Index for run_id joins
CREATE INDEX idx_raw_events_run_id ON raw.raw_events (run_id);
```

### Index for ingestion_runs

```sql
-- Composite index for common join pattern
CREATE INDEX idx_ingestion_runs_domain_entity ON raw.ingestion_runs (domain, entity_type);
```

### Computed Column Approach (Alternative)

```sql
-- Add computed columns for frequently accessed fields
ALTER TABLE raw.raw_events 
ADD COLUMN city_computed text GENERATED ALWAYS AS (payload->>'_city') STORED,
ADD COLUMN snapshot_date_computed date GENERATED ALWAYS AS ((payload->>'_snapshot_date')::date) STORED;

-- Then index the computed columns
CREATE INDEX idx_raw_events_city_snapshot_computed 
ON raw.raw_events (city_computed, snapshot_date_computed);
```

---

## Query Rewrite Patterns

### Filter Early

```sql
-- BAD: Filter after join
SELECT ... FROM raw.raw_events re
JOIN raw.ingestion_runs ir ON re.run_id = ir.run_id
WHERE ir.entity_type = 'listings_summary'

-- BETTER: CTE to filter first
WITH filtered_runs AS (
    SELECT run_id FROM raw.ingestion_runs
    WHERE domain = 'insideairbnb' AND entity_type = 'listings_summary'
)
SELECT ... FROM raw.raw_events re
WHERE re.run_id IN (SELECT run_id FROM filtered_runs)
```

### Reduce JSON Extraction

```sql
-- BAD: Extract same field multiple times
SELECT 
    (payload->>'price')::numeric as price,
    CASE WHEN (payload->>'price')::numeric > 500 THEN 'expensive' ELSE 'cheap' END
FROM raw.raw_events

-- BETTER: Extract once in CTE
WITH extracted AS (
    SELECT *, (payload->>'price')::numeric as price_num
    FROM raw.raw_events
)
SELECT price_num, CASE WHEN price_num > 500 THEN 'expensive' ELSE 'cheap' END
FROM extracted
```

### Avoid Repeated Scans

```sql
-- BAD: Multiple queries to same table
-- Query 1 for summary counts
-- Query 2 for price stats
-- Query 3 for availability

-- BETTER: Single query with multiple aggregations
SELECT 
    snapshot_date,
    COUNT(*) as listing_count,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) as median_price,
    AVG(availability_365) as avg_availability
FROM staging.stg_insideairbnb_listings_summary
GROUP BY snapshot_date
```

---

## dbt Materialization Strategy

### Current State (Views)

```yaml
# dbt_project.yml
models:
  cmi_analytics:
    staging:
      +materialized: view  # Every query re-executes
```

### Recommended for Performance

```yaml
# Materialize frequently-used staging models
models:
  cmi_analytics:
    staging:
      +materialized: view
      stg_insideairbnb_listings_summary:
        +materialized: table  # Pre-compute once
      stg_insideairbnb_listings_detailed:
        +materialized: table
    marts:
      +materialized: table  # Always materialize facts/dims
```

### Incremental Models (For Scale)

```sql
-- models/marts/fct_listings_snapshot.sql
{{
    config(
        materialized='incremental',
        unique_key=['listing_id', 'city', 'snapshot_date']
    )
}}

SELECT ...
FROM {{ ref('stg_insideairbnb_listings_summary') }}

{% if is_incremental() %}
WHERE snapshot_date > (SELECT MAX(snapshot_date) FROM {{ this }})
{% endif %}
```

---

## Docker PostgreSQL Tuning

### Current docker-compose.yml

```yaml
services:
  postgres:
    image: postgres:16
    # No resource limits = uses Docker defaults
```

### Recommended Settings

```yaml
services:
  postgres:
    image: postgres:16
    command: >
      postgres
      -c shared_buffers=256MB
      -c work_mem=64MB
      -c maintenance_work_mem=128MB
      -c effective_cache_size=512MB
    deploy:
      resources:
        limits:
          memory: 1G
```

**Parameter explanations**:
- `shared_buffers`: RAM for caching data (25% of available memory)
- `work_mem`: RAM per sort/hash operation (increase for complex queries)
- `maintenance_work_mem`: RAM for VACUUM, CREATE INDEX
- `effective_cache_size`: Hint for query planner (50-75% of available memory)

---

## Phase X: Performance & Cleanup Roadmap

### Priority 1: Indexes
1. Add city+snapshot index on raw_events
2. Add run_id index on raw_events
3. Measure query time reduction

### Priority 2: Materialization
1. Change staging models to tables
2. Add incremental logic to fact tables
3. Set up dbt run schedule

### Priority 3: Query Optimization
1. Profile analysis script queries
2. Rewrite slow queries using patterns above
3. Consider computed columns for hot fields

### Priority 4: Infrastructure
1. Add PostgreSQL tuning to docker-compose
2. Set up pg_stat_statements monitoring
3. Document baseline metrics

---

## Quick Reference

| Technique | Complexity | Impact |
|-----------|------------|--------|
| Add indexes | Low | High |
| Materialize staging | Low | Medium |
| Query rewrites | Medium | Medium |
| Computed columns | Medium | High |
| Incremental models | High | High |
| PostgreSQL tuning | Low | Low-Medium |

---

*This document is part of the post-MVP performance phase. Implement after MVP is stable.*
