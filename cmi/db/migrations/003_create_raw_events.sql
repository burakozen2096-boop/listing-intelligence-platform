-- Migration: 003_create_raw_events
-- Description: Create the raw_events table for append-only event storage
-- Date: 2026-01-19

CREATE TABLE IF NOT EXISTS raw.raw_events (
    id              SERIAL PRIMARY KEY,
    run_id          UUID NOT NULL,
    event_id        UUID NOT NULL,
    fetched_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    source_url      TEXT NOT NULL,
    payload_hash    VARCHAR(64) NOT NULL,
    domain          VARCHAR(100) NOT NULL,
    entity_type     VARCHAR(100) NOT NULL,
    listing_id      VARCHAR(100),
    payload         JSONB NOT NULL,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Foreign key to ingestion_runs
    CONSTRAINT fk_raw_events_run_id 
        FOREIGN KEY (run_id) 
        REFERENCES raw.ingestion_runs(run_id)
        ON DELETE RESTRICT
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_raw_events_run_id 
    ON raw.raw_events(run_id);

CREATE INDEX IF NOT EXISTS idx_raw_events_event_id 
    ON raw.raw_events(event_id);

CREATE INDEX IF NOT EXISTS idx_raw_events_payload_hash 
    ON raw.raw_events(payload_hash);

CREATE INDEX IF NOT EXISTS idx_raw_events_listing_id 
    ON raw.raw_events(listing_id);

CREATE INDEX IF NOT EXISTS idx_raw_events_fetched_at 
    ON raw.raw_events(fetched_at DESC);

CREATE INDEX IF NOT EXISTS idx_raw_events_domain 
    ON raw.raw_events(domain);

CREATE INDEX IF NOT EXISTS idx_raw_events_domain_entity 
    ON raw.raw_events(domain, entity_type);

-- Add comments
COMMENT ON TABLE raw.raw_events IS 'Append-only storage for all scraped events';
COMMENT ON COLUMN raw.raw_events.run_id IS 'FK to ingestion_runs - which run produced this event';
COMMENT ON COLUMN raw.raw_events.event_id IS 'Unique identifier for this event (UUID v4)';
COMMENT ON COLUMN raw.raw_events.fetched_at IS 'When the data was fetched from source';
COMMENT ON COLUMN raw.raw_events.source_url IS 'URL the data was fetched from';
COMMENT ON COLUMN raw.raw_events.payload_hash IS 'SHA-256 hash of the payload for deduplication';
COMMENT ON COLUMN raw.raw_events.domain IS 'Source domain (e.g., sahibinden)';
COMMENT ON COLUMN raw.raw_events.entity_type IS 'Type of entity (e.g., housing_sale)';
COMMENT ON COLUMN raw.raw_events.listing_id IS 'Source system listing ID';
COMMENT ON COLUMN raw.raw_events.payload IS 'Full scraped data as JSONB';
