{{
    config(
        materialized='table',
        schema='quality',
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Depends on stg_raw_events (sahibinden-specific)
Will be replaced with InsideAirbnb-specific quality metrics
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with run_metrics as (
    select
        run_id,
        run_date,
        domain,
        entity_type,
        filter_profile,
        event_count,
        duration_seconds,
        is_successful
    from {{ ref('stg_ingestion_runs') }}
    where is_successful = true
),

event_quality as (
    select
        run_id,
        count(*) as total_events,
        
        -- Null rate metrics
        count(case when price is null then 1 end) as null_price_count,
        count(case when area_m2 is null then 1 end) as null_area_count,
        count(case when district is null then 1 end) as null_district_count,
        count(case when listing_id is null then 1 end) as null_listing_id_count,
        
        -- Value validity
        count(case when price <= 0 then 1 end) as invalid_price_count,
        count(case when area_m2 <= 0 then 1 end) as invalid_area_count,
        
        -- Duplicates within run
        count(distinct listing_id) as unique_listings,
        count(distinct payload_hash) as unique_payloads
        
    from {{ ref('stg_raw_events') }}
    group by run_id
),

quality_scores as (
    select
        r.run_id,
        r.run_date,
        r.domain,
        r.entity_type,
        r.filter_profile,
        r.event_count,
        r.duration_seconds,
        
        e.total_events,
        e.unique_listings,
        e.unique_payloads,
        
        -- Null rates (0-1 scale, lower is better)
        round(e.null_price_count::numeric / nullif(e.total_events, 0), 4) as null_rate_price,
        round(e.null_area_count::numeric / nullif(e.total_events, 0), 4) as null_rate_area,
        round(e.null_district_count::numeric / nullif(e.total_events, 0), 4) as null_rate_district,
        round(e.null_listing_id_count::numeric / nullif(e.total_events, 0), 4) as null_rate_listing_id,
        
        -- Invalid value rates
        round(e.invalid_price_count::numeric / nullif(e.total_events, 0), 4) as invalid_rate_price,
        round(e.invalid_area_count::numeric / nullif(e.total_events, 0), 4) as invalid_rate_area,
        
        -- Duplication rate (1 = no duplicates, <1 = has duplicates)
        round(e.unique_listings::numeric / nullif(e.total_events, 0), 4) as uniqueness_rate,
        
        -- Overall quality score (weighted average, 0-100 scale)
        round(
            100.0 * (
                (1 - coalesce(e.null_price_count::numeric / nullif(e.total_events, 0), 0)) * 0.25 +
                (1 - coalesce(e.null_area_count::numeric / nullif(e.total_events, 0), 0)) * 0.15 +
                (1 - coalesce(e.null_district_count::numeric / nullif(e.total_events, 0), 0)) * 0.15 +
                (1 - coalesce(e.invalid_price_count::numeric / nullif(e.total_events, 0), 0)) * 0.20 +
                coalesce(e.unique_listings::numeric / nullif(e.total_events, 0), 0) * 0.25
            ), 1
        ) as quality_score
        
    from run_metrics r
    left join event_quality e on r.run_id = e.run_id
)

select
    *,
    current_timestamp as calculated_at
from quality_scores
