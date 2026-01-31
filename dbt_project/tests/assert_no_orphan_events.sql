-- Test: All raw events should have a corresponding ingestion run
-- Orphan events indicate data integrity issues

select
    e.event_id,
    e.run_id,
    e.fetched_at
from {{ source('raw', 'raw_events') }} e
left join {{ source('raw', 'ingestion_runs') }} r
    on e.run_id = r.run_id
where r.run_id is null
