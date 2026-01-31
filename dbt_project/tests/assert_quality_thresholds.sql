{{ config(enabled=false) }}

{# LEGACY TEST - DISABLED 2026-01-28: Depends on data_quality_metrics #}

-- Test: Quality scores should meet minimum thresholds
-- Runs with quality_score < 50 indicate serious data issues

select
    run_id,
    domain,
    entity_type,
    quality_score,
    run_date
from {{ ref('data_quality_metrics') }}
where quality_score < 50
