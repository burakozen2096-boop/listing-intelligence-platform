-- Migration: 001_create_raw_schema
-- Description: Create the raw schema for append-only event storage
-- Date: 2026-01-19

-- Create the raw schema
CREATE SCHEMA IF NOT EXISTS raw;

-- Add comment
COMMENT ON SCHEMA raw IS 'Append-only storage for raw ingested events';
