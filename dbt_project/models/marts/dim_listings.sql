{{
    config(
        materialized='table',
        schema='marts',
        unique_key='listing_id',
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Depends on stg_raw_events (sahibinden-specific)
Replacement: dim_listings_airbnb_scd2 (Phase 1)
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with latest_events as (
    select
        listing_id,
        -- Get the most recent event for each listing
        row_number() over (
            partition by listing_id 
            order by fetched_at desc
        ) as rn,
        event_id,
        run_id,
        fetched_at,
        title,
        price,
        currency,
        area_m2,
        room_count,
        bathroom_count,
        floor,
        total_floors,
        building_age,
        heating_type,
        district,
        neighborhood,
        latitude,
        longitude,
        price_per_m2,
        domain,
        source_url
    from {{ ref('stg_raw_events') }}
    where listing_id is not null
),

first_seen as (
    select
        listing_id,
        min(fetched_at) as first_seen_at,
        count(*) as total_observations
    from {{ ref('stg_raw_events') }}
    where listing_id is not null
    group by listing_id
)

select
    -- Natural key
    le.listing_id,
    
    -- Current attributes
    le.title,
    le.price as current_price,
    le.currency,
    le.area_m2,
    le.room_count,
    le.bathroom_count,
    le.floor,
    le.total_floors,
    le.building_age,
    le.heating_type,
    le.district,
    le.neighborhood,
    le.latitude,
    le.longitude,
    le.price_per_m2 as current_price_per_m2,
    
    -- Source metadata
    le.domain,
    le.source_url,
    
    -- Tracking fields
    fs.first_seen_at,
    le.fetched_at as last_seen_at,
    fs.total_observations,
    
    -- Technical fields
    le.event_id as latest_event_id,
    le.run_id as latest_run_id,
    current_timestamp as dbt_updated_at

from latest_events le
inner join first_seen fs on le.listing_id = fs.listing_id
where le.rn = 1
