{{
    config(
        materialized='table',
        schema='marts',
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Depends on fct_listing_snapshots (sahibinden chain)
Replacement: InsideAirbnb-specific market aggregations (Phase 1)
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with daily_listings as (
    select
        snapshot_date,
        district,
        listing_id,
        price,
        area_m2,
        price_per_m2,
        room_count
    from {{ ref('fct_listing_snapshots') }}
),

aggregated as (
    select
        snapshot_date,
        district,
        
        -- Volume metrics
        count(distinct listing_id) as listing_count,
        
        -- Price metrics
        avg(price) as avg_price,
        percentile_cont(0.5) within group (order by price) as median_price,
        min(price) as min_price,
        max(price) as max_price,
        stddev(price) as price_stddev,
        
        -- Price per m2 metrics
        avg(price_per_m2) as avg_price_per_m2,
        percentile_cont(0.5) within group (order by price_per_m2) as median_price_per_m2,
        
        -- Area metrics
        avg(area_m2) as avg_area_m2,
        percentile_cont(0.5) within group (order by area_m2) as median_area_m2,
        
        -- Room distribution
        avg(room_count) as avg_room_count,
        count(case when room_count <= 2 then 1 end) as studios_and_1br_count,
        count(case when room_count between 3 and 4 then 1 end) as two_to_three_br_count,
        count(case when room_count >= 5 then 1 end) as four_plus_br_count
        
    from daily_listings
    where price is not null and price > 0
    group by snapshot_date, district
)

select
    snapshot_date,
    district,
    listing_count,
    
    -- Price metrics (rounded)
    round(avg_price::numeric, 0) as avg_price,
    round(median_price::numeric, 0) as median_price,
    round(min_price::numeric, 0) as min_price,
    round(max_price::numeric, 0) as max_price,
    round(price_stddev::numeric, 0) as price_stddev,
    
    -- Price per m2 (rounded)
    round(avg_price_per_m2::numeric, 0) as avg_price_per_m2,
    round(median_price_per_m2::numeric, 0) as median_price_per_m2,
    
    -- Area metrics (rounded)
    round(avg_area_m2::numeric, 1) as avg_area_m2,
    round(median_area_m2::numeric, 1) as median_area_m2,
    
    -- Room distribution
    round(avg_room_count::numeric, 1) as avg_room_count,
    studios_and_1br_count,
    two_to_three_br_count,
    four_plus_br_count,
    
    -- Technical
    current_timestamp as dbt_updated_at

from aggregated
