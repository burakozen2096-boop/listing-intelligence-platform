{{
    config(
        materialized='incremental',
        schema='marts',
        unique_key=['listing_id', 'run_id'],
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Depends on stg_raw_events (sahibinden-specific)
Replacement: fct_listings_snapshot (Phase 1)
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with events as (
    select
        event_id,
        run_id,
        listing_id,
        fetched_at,
        title,
        price,
        currency,
        area_m2,
        room_count,
        price_per_m2,
        district,
        neighborhood,
        payload_hash
    from {{ ref('stg_raw_events') }}
    where listing_id is not null
    
    {% if is_incremental() %}
    -- Only process new runs in incremental mode
    and run_id not in (select distinct run_id from {{ this }})
    {% endif %}
),

runs as (
    select
        run_id,
        run_date,
        filter_profile,
        is_successful
    from {{ ref('stg_ingestion_runs') }}
    where is_successful = true
)

select
    -- Composite key
    e.listing_id,
    e.run_id,
    
    -- Snapshot date
    r.run_date as snapshot_date,
    e.fetched_at,
    
    -- Point-in-time values
    e.price,
    e.currency,
    e.area_m2,
    e.room_count,
    e.price_per_m2,
    e.district,
    e.neighborhood,
    
    -- Deduplication
    e.payload_hash,
    
    -- Run context
    r.filter_profile,
    
    -- Technical
    e.event_id,
    current_timestamp as dbt_updated_at

from events e
inner join runs r on e.run_id = r.run_id
