-- Migration: 002_create_ingestion_runs
-- Description: Create the ingestion_runs table to track each ingestion execution
-- Date: 2026-01-19

CREATE TABLE IF NOT EXISTS raw.ingestion_runs (
    id              SERIAL PRIMARY KEY,
    run_id          UUID NOT NULL UNIQUE,
    started_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMP WITH TIME ZONE,
    status          VARCHAR(50) NOT NULL DEFAULT 'running',
    domain          VARCHAR(100) NOT NULL,
    entity_type     VARCHAR(100) NOT NULL,
    filter_profile  VARCHAR(100),
    event_count     INTEGER DEFAULT 0,
    error_message   TEXT,
    metadata        JSONB DEFAULT '{}'::jsonb,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_ingestion_runs_run_id 
    ON raw.ingestion_runs(run_id);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_started_at 
    ON raw.ingestion_runs(started_at DESC);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_domain 
    ON raw.ingestion_runs(domain);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_status 
    ON raw.ingestion_runs(status);

-- Add comments
COMMENT ON TABLE raw.ingestion_runs IS 'Tracks each ingestion run with metadata and status';
COMMENT ON COLUMN raw.ingestion_runs.run_id IS 'Unique identifier for the run (UUID v4)';
COMMENT ON COLUMN raw.ingestion_runs.status IS 'Run status: running, completed, failed';
COMMENT ON COLUMN raw.ingestion_runs.domain IS 'Source domain (e.g., sahibinden, demo)';
COMMENT ON COLUMN raw.ingestion_runs.entity_type IS 'Type of entity (e.g., housing_sale)';
COMMENT ON COLUMN raw.ingestion_runs.filter_profile IS 'Filter profile used (small, medium, full)';
