{{
    config(
        materialized='incremental',
        schema='marts',
        unique_key='listing_scd_key',
        on_schema_change='append_new_columns'
    )
}}

/*
    SCD Type 2 Dimension for InsideAirbnb Listings
    
    Tracks changes in listing attributes over time:
    - Price changes
    - Availability changes
    - Minimum nights changes
    - Room type changes (rare but possible)
    
    Grain: listing_id + valid_from (one row per version)
*/

with source as (
    -- Use summary data for SCD2 dimension
    select
        listing_id,
        city,
        snapshot_date,
        listing_name,
        host_id,
        neighbourhood,
        latitude,
        longitude,
        room_type,
        price,
        minimum_nights,
        availability_365,
        number_of_reviews,
        host_listings_count,
        fetched_at,
        payload_hash
    from {{ ref('stg_insideairbnb_listings_summary') }}
),

-- Deduplicate by listing + snapshot (take first event per snapshot)
deduplicated as (
    select *,
        row_number() over (
            partition by listing_id, snapshot_date
            order by fetched_at
        ) as rn
    from source
),

unique_snapshots as (
    select * from deduplicated where rn = 1
),

-- Create hash of tracked attributes to detect changes
with_change_hash as (
    select
        *,
        {{ dbt_utils.generate_surrogate_key([
            'price',
            'minimum_nights',
            'availability_365',
            'room_type',
            'neighbourhood'
        ]) }} as attribute_hash
    from unique_snapshots
),

-- Detect changes using lag
with_change_detection as (
    select
        *,
        lag(attribute_hash) over (
            partition by listing_id
            order by snapshot_date
        ) as prev_attribute_hash
    from with_change_hash
),

-- Filter to only changed records (or first appearance)
changed_records as (
    select *
    from with_change_detection
    where prev_attribute_hash is null 
       or attribute_hash != prev_attribute_hash
),

-- Add SCD2 validity columns
with_validity as (
    select
        -- Surrogate key for this version
        {{ dbt_utils.generate_surrogate_key(['listing_id', 'snapshot_date']) }} as listing_scd_key,
        
        -- Natural key
        listing_id,
        
        -- SCD2 validity
        snapshot_date as valid_from,
        lead(snapshot_date) over (
            partition by listing_id
            order by snapshot_date
        ) as valid_to,
        
        -- Attributes (Type 2 - tracked for changes)
        price,
        minimum_nights,
        availability_365,
        room_type,
        neighbourhood,
        
        -- Attributes (Type 1 - overwritten)
        city,
        listing_name,
        host_id,
        latitude,
        longitude,
        number_of_reviews,
        host_listings_count,
        
        -- Audit
        attribute_hash,
        payload_hash,
        fetched_at as first_seen_at,
        current_timestamp as dbt_updated_at
        
    from changed_records
)

select
    listing_scd_key,
    listing_id,
    
    -- SCD2 columns
    valid_from,
    coalesce(valid_to, '9999-12-31'::date) as valid_to,
    case when valid_to is null then true else false end as is_current,
    
    -- Tracked attributes
    price,
    minimum_nights,
    availability_365,
    room_type,
    neighbourhood,
    
    -- Type 1 attributes
    city,
    listing_name,
    host_id,
    latitude,
    longitude,
    number_of_reviews,
    host_listings_count,
    
    -- Audit
    attribute_hash,
    payload_hash,
    first_seen_at,
    dbt_updated_at

from with_validity

{% if is_incremental() %}
where valid_from > (select max(valid_from) from {{ this }})
{% endif %}
