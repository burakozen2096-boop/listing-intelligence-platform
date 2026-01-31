{{ config(enabled=false) }}

{# LEGACY TEST - DISABLED 2026-01-28: Depends on stg_raw_events #}

-- Test: All parsed prices should be positive
-- Negative or zero prices indicate parsing errors

select
    event_id,
    listing_id,
    price,
    fetched_at
from {{ ref('stg_raw_events') }}
where price is not null
  and price <= 0
