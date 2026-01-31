{{ config(enabled=false) }}

{# 
LEGACY SNAPSHOT - DISABLED 2026-01-28
Reason: Depends on stg_raw_events (Sahibinden legacy model).
For InsideAirbnb, use fct_listings_snapshot instead.
See: memory_bank/11_REFACTOR_LOG.md
#}

{% snapshot snap_listings %}

{{
    config(
        target_schema='snapshots',
        unique_key='listing_id',
        strategy='check',
        check_cols=['price', 'title', 'area_m2', 'room_count', 'district', 'neighborhood'],
        invalidate_hard_deletes=True,
        enabled=false
    )
}}

select
    listing_id,
    title,
    price,
    currency,
    area_m2,
    room_count,
    bathroom_count,
    floor,
    total_floors,
    building_age,
    heating_type,
    district,
    neighborhood,
    latitude,
    longitude,
    price_per_m2,
    domain,
    source_url,
    fetched_at as last_fetched_at
from {{ ref('stg_raw_events') }}
where listing_id is not null

{% endsnapshot %}
