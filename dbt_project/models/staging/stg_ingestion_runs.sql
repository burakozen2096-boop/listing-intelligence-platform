{{
    config(
        materialized='view',
        schema='staging'
    )
}}

with source as (
    select * from {{ source('raw', 'ingestion_runs') }}
),

transformed as (
    select
        -- Identifiers
        run_id,
        
        -- Timestamps
        started_at,
        completed_at,
        
        -- Run metadata
        status,
        domain,
        entity_type,
        filter_profile,
        event_count,
        error_message,
        
        -- Derived fields
        case 
            when completed_at is not null 
            then extract(epoch from (completed_at - started_at))
            else null 
        end as duration_seconds,
        
        case 
            when status = 'completed' then true
            else false
        end as is_successful,
        
        -- Extract from metadata JSONB
        metadata->>'max_pages' as config_max_pages,
        metadata->>'max_listings' as config_max_listings,
        metadata->'districts' as config_districts,
        
        -- Date dimensions for aggregation
        date_trunc('day', started_at) as run_date,
        date_trunc('week', started_at) as run_week,
        date_trunc('month', started_at) as run_month,
        
        -- Raw metadata
        metadata as metadata_raw
        
    from source
)

select * from transformed
