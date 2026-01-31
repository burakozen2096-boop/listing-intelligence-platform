{{
    config(
        materialized='incremental',
        schema='marts',
        unique_key='snapshot_key',
        on_schema_change='append_new_columns'
    )
}}

/*
    Snapshot Fact Table for InsideAirbnb Listings
    
    Records point-in-time state of each listing at each snapshot.
    
    Grain: listing_id + city + snapshot_date
    
    Use cases:
    - Track listing availability over time
    - Analyze price changes
    - Monitor market entry/exit
*/

with listings as (
    -- Use summary data for snapshot facts
    select
        listing_id,
        city,
        snapshot_date,
        listing_name,
        host_id,
        neighbourhood,
        room_type,
        price,
        minimum_nights,
        availability_365,
        number_of_reviews,
        reviews_per_month,
        last_review,
        host_listings_count,
        latitude,
        longitude,
        fetched_at,
        run_id,
        event_id,
        payload_hash
    from {{ ref('stg_insideairbnb_listings_summary') }}
),

-- Deduplicate: one row per listing per city per snapshot
deduplicated as (
    select *,
        row_number() over (
            partition by listing_id, city, snapshot_date
            order by fetched_at
        ) as rn
    from listings
),

unique_snapshots as (
    select * from deduplicated where rn = 1
),

-- Add derived metrics
enriched as (
    select
        -- Surrogate key
        {{ dbt_utils.generate_surrogate_key(['listing_id', 'city', 'snapshot_date']) }} as snapshot_key,
        
        -- Natural keys
        listing_id,
        city,
        snapshot_date,
        
        -- Listing attributes
        listing_name,
        host_id,
        neighbourhood,
        room_type,
        
        -- Metrics
        price,
        minimum_nights,
        availability_365,
        number_of_reviews,
        reviews_per_month,
        last_review,
        host_listings_count,
        
        -- Location
        latitude,
        longitude,
        
        -- Derived: availability tier
        case
            when availability_365 = 0 then 'unavailable'
            when availability_365 <= 30 then 'low'
            when availability_365 <= 180 then 'medium'
            when availability_365 <= 300 then 'high'
            else 'always'
        end as availability_tier,
        
        -- Derived: price tier (per city percentiles would be better, but simple for now)
        case
            when price <= 50 then 'budget'
            when price <= 100 then 'mid_range'
            when price <= 200 then 'upscale'
            else 'luxury'
        end as price_tier,
        
        -- Derived: is professional host
        case when host_listings_count > 1 then true else false end as is_professional_host,
        
        -- Derived: is long term rental
        case when minimum_nights >= 28 then true else false end as is_long_term,
        
        -- Audit
        run_id,
        event_id,
        payload_hash,
        fetched_at,
        current_timestamp as dbt_updated_at
        
    from unique_snapshots
)

select * from enriched

{% if is_incremental() %}
where snapshot_date > (select coalesce(max(snapshot_date), '1900-01-01') from {{ this }})
{% endif %}
