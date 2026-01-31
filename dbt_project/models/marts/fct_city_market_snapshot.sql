{{
    config(
        materialized='table',
        schema='marts'
    )
}}

/*
    City-level market snapshot aggregations.
    
    Grain: city + snapshot_date
    
    Provides summary metrics for each city at each snapshot point.
*/

with listings as (
    -- Use summary data for market overview (cleaner, ~16 cols)
    select * from {{ ref('stg_insideairbnb_listings_summary') }}
),

aggregated as (
    select
        city,
        snapshot_date,
        
        -- Counts
        count(distinct listing_id) as total_listings,
        count(distinct host_id) as total_hosts,
        count(distinct neighbourhood) as total_neighbourhoods,
        
        -- Room type breakdown
        count(case when room_type = 'Entire home/apt' then 1 end) as entire_home_count,
        count(case when room_type = 'Private room' then 1 end) as private_room_count,
        count(case when room_type = 'Shared room' then 1 end) as shared_room_count,
        count(case when room_type = 'Hotel room' then 1 end) as hotel_room_count,
        
        -- Pricing (exclude nulls and zeros)
        round((avg(price) filter (where price > 0))::numeric, 2) as avg_price,
        round((percentile_cont(0.5) within group (order by price) filter (where price > 0))::numeric, 2) as median_price,
        min(price) filter (where price > 0) as min_price,
        max(price) filter (where price > 0) as max_price,
        
        -- Reviews
        round(avg(number_of_reviews)::numeric, 1) as avg_reviews_per_listing,
        sum(number_of_reviews) as total_reviews,
        round((avg(reviews_per_month) filter (where reviews_per_month is not null))::numeric, 2) as avg_reviews_per_month,
        
        -- Availability
        round(avg(availability_365)::numeric, 1) as avg_availability_365,
        count(case when availability_365 = 0 then 1 end) as zero_availability_count,
        count(case when availability_365 > 300 then 1 end) as high_availability_count,
        
        -- Minimum nights
        round(avg(minimum_nights)::numeric, 1) as avg_minimum_nights,
        count(case when minimum_nights >= 30 then 1 end) as long_term_rental_count,
        
        -- Multi-listing hosts
        round(avg(host_listings_count)::numeric, 1) as avg_host_listings,
        
        -- Audit
        max(fetched_at) as latest_fetch,
        count(*) as raw_event_count
        
    from listings
    group by city, snapshot_date
)

select
    -- Generate surrogate key
    {{ dbt_utils.generate_surrogate_key(['city', 'snapshot_date']) }} as snapshot_key,
    *,
    current_timestamp as dbt_updated_at
from aggregated
