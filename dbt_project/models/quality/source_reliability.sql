{{
    config(
        materialized='table',
        schema='quality',
        enabled=false
    )
}}

{# 
LEGACY MODEL - DISABLED 2026-01-27
Reason: Depends on data_quality_metrics (sahibinden chain)
Will be replaced with InsideAirbnb-specific reliability metrics
See: docs/legacy/SAHIBINDEN_ARCHIVE.md
#}

with daily_runs as (
    select
        domain,
        entity_type,
        run_date,
        count(*) as runs_per_day,
        sum(case when is_successful then 1 else 0 end) as successful_runs,
        avg(duration_seconds) as avg_duration,
        sum(event_count) as total_events
    from {{ ref('stg_ingestion_runs') }}
    group by domain, entity_type, run_date
),

quality_by_domain as (
    select
        domain,
        entity_type,
        avg(quality_score) as avg_quality_score,
        min(quality_score) as min_quality_score,
        max(quality_score) as max_quality_score,
        stddev(quality_score) as quality_stddev,
        count(*) as total_runs
    from {{ ref('data_quality_metrics') }}
    group by domain, entity_type
),

freshness as (
    select
        domain,
        entity_type,
        max(run_date) as last_run_date,
        current_date - max(run_date)::date as days_since_last_run
    from {{ ref('stg_ingestion_runs') }}
    where is_successful = true
    group by domain, entity_type
),

reliability_scores as (
    select
        q.domain,
        q.entity_type,
        q.total_runs,
        q.avg_quality_score,
        q.min_quality_score,
        q.max_quality_score,
        q.quality_stddev,
        f.last_run_date,
        f.days_since_last_run,
        
        -- Freshness score (100 if today, decreasing with age)
        greatest(0, 100 - (f.days_since_last_run * 10)) as freshness_score,
        
        -- Consistency score (lower stddev = higher consistency)
        case 
            when q.quality_stddev is null or q.quality_stddev = 0 then 100
            when q.quality_stddev < 5 then 90
            when q.quality_stddev < 10 then 75
            when q.quality_stddev < 20 then 50
            else 25
        end as consistency_score,
        
        -- Overall reliability (weighted)
        round(
            q.avg_quality_score * 0.50 +
            greatest(0, 100 - (coalesce(f.days_since_last_run, 30) * 10)) * 0.30 +
            case 
                when q.quality_stddev is null or q.quality_stddev = 0 then 100
                when q.quality_stddev < 5 then 90
                when q.quality_stddev < 10 then 75
                when q.quality_stddev < 20 then 50
                else 25
            end * 0.20
        , 1) as reliability_score
        
    from quality_by_domain q
    left join freshness f on q.domain = f.domain and q.entity_type = f.entity_type
)

select
    *,
    case 
        when reliability_score >= 80 then 'HIGH'
        when reliability_score >= 60 then 'MEDIUM'
        when reliability_score >= 40 then 'LOW'
        else 'CRITICAL'
    end as reliability_tier,
    current_timestamp as calculated_at
from reliability_scores
