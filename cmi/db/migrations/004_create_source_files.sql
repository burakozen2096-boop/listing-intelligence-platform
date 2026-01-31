-- Migration: 004_create_source_files
-- Description: Create source_files table for snapshot registry (InsideAirbnb)
-- Date: 2026-01-26

-- Source files registry for tracking downloaded/loaded snapshot files
CREATE TABLE IF NOT EXISTS raw.source_files (
    id SERIAL PRIMARY KEY,
    
    -- Source identification
    city VARCHAR(100) NOT NULL,
    dataset_type VARCHAR(50) NOT NULL,  -- 'listings', 'calendar', 'reviews'
    snapshot_date DATE NOT NULL,
    
    -- File metadata
    url TEXT NOT NULL,
    file_path TEXT,  -- Local path after download
    sha256 VARCHAR(64),
    file_size_bytes BIGINT,
    row_count INTEGER,
    
    -- Lifecycle timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    downloaded_at TIMESTAMPTZ,
    loaded_at TIMESTAMPTZ,
    
    -- Status tracking
    status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- pending, downloaded, loading, loaded, failed
    error_message TEXT,
    
    -- Link to ingestion run
    run_id UUID REFERENCES raw.ingestion_runs(run_id),
    
    -- Prevent duplicate snapshots
    UNIQUE(city, dataset_type, snapshot_date)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_source_files_city ON raw.source_files(city);
CREATE INDEX IF NOT EXISTS idx_source_files_status ON raw.source_files(status);
CREATE INDEX IF NOT EXISTS idx_source_files_snapshot_date ON raw.source_files(snapshot_date);
CREATE INDEX IF NOT EXISTS idx_source_files_dataset_type ON raw.source_files(dataset_type);

-- Comments
COMMENT ON TABLE raw.source_files IS 'Registry of InsideAirbnb snapshot files for tracking downloads and loads';
COMMENT ON COLUMN raw.source_files.city IS 'City name (e.g., amsterdam, london, paris)';
COMMENT ON COLUMN raw.source_files.dataset_type IS 'Dataset type: listings, calendar, reviews';
COMMENT ON COLUMN raw.source_files.snapshot_date IS 'Date of the snapshot (from InsideAirbnb)';
COMMENT ON COLUMN raw.source_files.sha256 IS 'SHA-256 hash of the file for integrity checking';
COMMENT ON COLUMN raw.source_files.status IS 'Status: pending, downloaded, loading, loaded, failed';
