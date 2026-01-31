{{
    config(
        materialized='view',
        schema='staging'
    )
}}

/*
    Staging model for InsideAirbnb SUMMARY listings data.
    
    Filters to only listings_summary dataset type by joining with source_files.
    Summary data has ~16 columns (basic listing info, price, location).
    
    Source: raw.raw_events joined with raw.ingestion_runs
    Filter: entity_type = 'listings_summary'
*/

with runs as (
    select 
        run_id,
        entity_type as dataset_type
    from {{ source('raw', 'ingestion_runs') }}
    where domain = 'insideairbnb'
      and entity_type = 'listings_summary'
),

source as (
    select
        e.event_id,
        e.run_id,
        e.fetched_at,
        e.listing_id,
        e.payload,
        e.payload_hash,
        e.created_at
    from {{ source('raw', 'raw_events') }} e
    inner join runs r on e.run_id = r.run_id
    where e.domain = 'insideairbnb'
),

parsed as (
    select
        event_id,
        run_id,
        fetched_at,
        listing_id::bigint as listing_id,
        
        -- Dataset type marker
        'listings_summary' as dataset_type,
        
        -- City and snapshot metadata
        payload->>'_city' as city,
        (payload->>'_snapshot_date')::date as snapshot_date,
        
        -- Core listing fields
        payload->>'name' as listing_name,
        (nullif(payload->>'host_id', ''))::bigint as host_id,
        payload->>'host_name' as host_name,
        payload->>'neighbourhood' as neighbourhood,
        payload->>'neighbourhood_group' as neighbourhood_group,
        
        -- Location
        (nullif(payload->>'latitude', ''))::numeric as latitude,
        (nullif(payload->>'longitude', ''))::numeric as longitude,
        
        -- Listing attributes
        payload->>'room_type' as room_type,
        (nullif(payload->>'price', ''))::numeric as price,
        (nullif(payload->>'minimum_nights', ''))::numeric::integer as minimum_nights,
        
        -- Reviews
        (nullif(payload->>'number_of_reviews', ''))::numeric::integer as number_of_reviews,
        case when payload->>'last_review' = '' then null else (payload->>'last_review')::date end as last_review,
        (nullif(payload->>'reviews_per_month', ''))::numeric as reviews_per_month,
        (nullif(payload->>'number_of_reviews_ltm', ''))::numeric::integer as number_of_reviews_ltm,
        
        -- Host info
        (nullif(payload->>'calculated_host_listings_count', ''))::numeric::integer as host_listings_count,
        
        -- Availability
        (nullif(payload->>'availability_365', ''))::numeric::integer as availability_365,
        
        -- License
        payload->>'license' as license,
        
        -- Audit
        payload_hash,
        created_at
        
    from source
)

select * from parsed
