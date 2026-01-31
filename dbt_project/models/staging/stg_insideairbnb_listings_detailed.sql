{{
    config(
        materialized='view',
        schema='staging'
    )
}}

/*
    Staging model for InsideAirbnb DETAILED listings data.
    
    Filters to only listings_detailed dataset type by joining with ingestion_runs.
    Detailed data has ~75 columns (full listing info including amenities, descriptions).
    
    Source: raw.raw_events joined with raw.ingestion_runs
    Filter: entity_type = 'listings_detailed'
*/

with runs as (
    select 
        run_id,
        entity_type as dataset_type
    from {{ source('raw', 'ingestion_runs') }}
    where domain = 'insideairbnb'
      and entity_type = 'listings_detailed'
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
        'listings_detailed' as dataset_type,
        
        -- City and snapshot metadata
        payload->>'_city' as city,
        (payload->>'_snapshot_date')::date as snapshot_date,
        
        -- Core listing fields
        payload->>'name' as listing_name,
        payload->>'description' as description,
        payload->>'neighborhood_overview' as neighborhood_overview,
        payload->>'picture_url' as picture_url,
        
        -- Host info
        (nullif(payload->>'host_id', ''))::bigint as host_id,
        payload->>'host_name' as host_name,
        payload->>'host_since' as host_since,
        payload->>'host_location' as host_location,
        payload->>'host_about' as host_about,
        payload->>'host_response_time' as host_response_time,
        payload->>'host_response_rate' as host_response_rate,
        payload->>'host_acceptance_rate' as host_acceptance_rate,
        payload->>'host_is_superhost' as host_is_superhost,
        (nullif(payload->>'host_listings_count', ''))::numeric::integer as host_listings_count,
        (nullif(payload->>'host_total_listings_count', ''))::numeric::integer as host_total_listings_count,
        payload->>'host_identity_verified' as host_identity_verified,
        
        -- Location
        payload->>'neighbourhood' as neighbourhood,
        payload->>'neighbourhood_cleansed' as neighbourhood_cleansed,
        payload->>'neighbourhood_group_cleansed' as neighbourhood_group_cleansed,
        (nullif(payload->>'latitude', ''))::numeric as latitude,
        (nullif(payload->>'longitude', ''))::numeric as longitude,
        
        -- Property info
        payload->>'property_type' as property_type,
        payload->>'room_type' as room_type,
        (nullif(payload->>'accommodates', ''))::numeric::integer as accommodates,
        (nullif(payload->>'bathrooms', ''))::numeric as bathrooms,
        payload->>'bathrooms_text' as bathrooms_text,
        (nullif(payload->>'bedrooms', ''))::numeric::integer as bedrooms,
        (nullif(payload->>'beds', ''))::numeric::integer as beds,
        payload->>'amenities' as amenities,
        
        -- Pricing (handle $ prefix if present)
        (nullif(regexp_replace(payload->>'price', '[$,]', '', 'g'), ''))::numeric as price,
        
        -- Booking rules
        (nullif(payload->>'minimum_nights', ''))::numeric::integer as minimum_nights,
        (nullif(payload->>'maximum_nights', ''))::numeric::integer as maximum_nights,
        (nullif(payload->>'minimum_minimum_nights', ''))::numeric::integer as minimum_minimum_nights,
        (nullif(payload->>'maximum_minimum_nights', ''))::numeric::integer as maximum_minimum_nights,
        (nullif(payload->>'minimum_maximum_nights', ''))::numeric::integer as minimum_maximum_nights,
        (nullif(payload->>'maximum_maximum_nights', ''))::numeric::integer as maximum_maximum_nights,
        (nullif(payload->>'minimum_nights_avg_ntm', ''))::numeric as minimum_nights_avg_ntm,
        (nullif(payload->>'maximum_nights_avg_ntm', ''))::numeric as maximum_nights_avg_ntm,
        
        -- Availability
        (nullif(payload->>'availability_30', ''))::numeric::integer as availability_30,
        (nullif(payload->>'availability_60', ''))::numeric::integer as availability_60,
        (nullif(payload->>'availability_90', ''))::numeric::integer as availability_90,
        (nullif(payload->>'availability_365', ''))::numeric::integer as availability_365,
        payload->>'calendar_last_scraped' as calendar_last_scraped,
        
        -- Reviews
        (nullif(payload->>'number_of_reviews', ''))::numeric::integer as number_of_reviews,
        (nullif(payload->>'number_of_reviews_ltm', ''))::numeric::integer as number_of_reviews_ltm,
        (nullif(payload->>'number_of_reviews_l30d', ''))::numeric::integer as number_of_reviews_l30d,
        case when payload->>'first_review' = '' then null else (payload->>'first_review')::date end as first_review,
        case when payload->>'last_review' = '' then null else (payload->>'last_review')::date end as last_review,
        (nullif(payload->>'review_scores_rating', ''))::numeric as review_scores_rating,
        (nullif(payload->>'review_scores_accuracy', ''))::numeric as review_scores_accuracy,
        (nullif(payload->>'review_scores_cleanliness', ''))::numeric as review_scores_cleanliness,
        (nullif(payload->>'review_scores_checkin', ''))::numeric as review_scores_checkin,
        (nullif(payload->>'review_scores_communication', ''))::numeric as review_scores_communication,
        (nullif(payload->>'review_scores_location', ''))::numeric as review_scores_location,
        (nullif(payload->>'review_scores_value', ''))::numeric as review_scores_value,
        (nullif(payload->>'reviews_per_month', ''))::numeric as reviews_per_month,
        
        -- License and instant book
        payload->>'license' as license,
        payload->>'instant_bookable' as instant_bookable,
        
        -- Calculated fields
        (nullif(payload->>'calculated_host_listings_count', ''))::numeric::integer as calculated_host_listings_count,
        (nullif(payload->>'calculated_host_listings_count_entire_homes', ''))::numeric::integer as calculated_host_listings_count_entire_homes,
        (nullif(payload->>'calculated_host_listings_count_private_rooms', ''))::numeric::integer as calculated_host_listings_count_private_rooms,
        (nullif(payload->>'calculated_host_listings_count_shared_rooms', ''))::numeric::integer as calculated_host_listings_count_shared_rooms,
        
        -- Audit
        payload_hash,
        created_at
        
    from source
)

select * from parsed
