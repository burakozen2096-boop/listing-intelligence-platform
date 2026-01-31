{{
    config(
        materialized='view',
        schema='staging',
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Sahibinden pipeline deprecated. This model:
- Filters for entity_type = 'housing_sale' (sahibinden-specific)
- Has unsafe casts (room_count "3+1" → int fails)
- Replaced by stg_insideairbnb_listings for InsideAirbnb data
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with source as (
    select * from {{ source('raw', 'raw_events') }}
),

parsed as (
    select
        -- Identifiers
        event_id,
        run_id,
        listing_id,
        
        -- Timestamps
        fetched_at,
        
        -- Source metadata
        source_url,
        payload_hash,
        domain,
        entity_type,
        
        -- Extract fields from JSONB payload
        payload->>'title' as title,
        (payload->>'price')::numeric as price,
        payload->>'currency' as currency,
        (payload->>'area_m2')::numeric as area_m2,
        (payload->>'room_count')::int as room_count,
        (payload->>'bathroom_count')::int as bathroom_count,
        (payload->>'floor')::int as floor,
        (payload->>'total_floors')::int as total_floors,
        (payload->>'building_age')::int as building_age,
        payload->>'heating_type' as heating_type,
        payload->>'district' as district,
        payload->>'neighborhood' as neighborhood,
        (payload->>'latitude')::numeric as latitude,
        (payload->>'longitude')::numeric as longitude,
        payload->>'listing_date' as listing_date_raw,
        payload->>'description' as description,
        payload->'features' as features_json,
        payload->'images' as images_json,
        
        -- Derived fields
        case 
            when (payload->>'area_m2')::numeric > 0 
            then (payload->>'price')::numeric / (payload->>'area_m2')::numeric 
            else null 
        end as price_per_m2,
        
        -- Raw payload for debugging
        payload as payload_raw
        
    from source
    where entity_type = 'housing_sale'
)

select * from parsed
