-- ============================================================
-- Migration 001: Add blockchain record identity & STALE status
-- Idempotent, non-destructive: preserves all existing rows.
-- ============================================================

BEGIN;

ALTER TABLE blockchain_records
    ADD COLUMN IF NOT EXISTS chain_id VARCHAR(20),
    ADD COLUMN IF NOT EXISTS contract_address VARCHAR(42),
    ADD COLUMN IF NOT EXISTS deployment_id VARCHAR(64);

ALTER TABLE blockchain_records
    DROP CONSTRAINT IF EXISTS blockchain_records_blockchain_status_check;

ALTER TABLE blockchain_records
    DROP CONSTRAINT IF EXISTS blockchain_status_valid;

ALTER TABLE blockchain_records
    ADD CONSTRAINT blockchain_records_blockchain_status_check
    CHECK (blockchain_status IN ('PENDING', 'CONFIRMED', 'FAILED', 'STALE'));

COMMIT;
