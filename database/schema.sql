-- ============================================================
-- Smart Meter Fraud Detection — PostgreSQL Schema
-- ============================================================

CREATE TABLE IF NOT EXISTS meters (
    id              SERIAL PRIMARY KEY,
    meter_id        VARCHAR(20) UNIQUE NOT NULL,
    consumer_id     VARCHAR(50) NOT NULL,
    location        VARCHAR(150) NOT NULL,
    installation_date DATE NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS meter_readings (
    id              SERIAL PRIMARY KEY,
    meter_id        VARCHAR(20) NOT NULL REFERENCES meters(meter_id) ON DELETE CASCADE,
    timestamp       TIMESTAMP NOT NULL,
    consumption_kwh NUMERIC(10, 4) NOT NULL,
    voltage         NUMERIC(6, 2) NOT NULL,
    current         NUMERIC(6, 2) NOT NULL,
    power_factor    NUMERIC(4, 3) NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fraud_predictions (
    id                  SERIAL PRIMARY KEY,
    meter_id            VARCHAR(20) NOT NULL REFERENCES meters(meter_id) ON DELETE CASCADE,
    reading_id          INTEGER REFERENCES meter_readings(id) ON DELETE SET NULL,
    fraud_probability   NUMERIC(6, 5) NOT NULL,
    risk_score          INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level          VARCHAR(10) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    prediction          VARCHAR(20) NOT NULL CHECK (prediction IN ('NORMAL', 'SUSPICIOUS')),
    model_version        VARCHAR(30) NOT NULL,
    explanation         JSONB,
    created_at          TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS blockchain_records (
    id                      SERIAL PRIMARY KEY,
    fraud_prediction_id     INTEGER UNIQUE NOT NULL REFERENCES fraud_predictions(id) ON DELETE CASCADE,
    meter_id                VARCHAR(20) NOT NULL,
    data_hash               VARCHAR(64) NOT NULL,
    transaction_hash        VARCHAR(66),
    block_number            BIGINT,
    on_chain_record_id      BIGINT, -- id returned by the smart contract, needed for re-verification
    chain_id                VARCHAR(20),
    contract_address        VARCHAR(42),
    deployment_id           VARCHAR(64),
    blockchain_status       VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                             CHECK (blockchain_status IN ('PENDING', 'CONFIRMED', 'FAILED', 'STALE')),
    verification_status     VARCHAR(20) DEFAULT 'UNVERIFIED'
                             CHECK (verification_status IN ('UNVERIFIED', 'VERIFIED', 'TAMPERED')),
    created_at              TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for frequently queried fields
CREATE INDEX IF NOT EXISTS idx_readings_meter_id   ON meter_readings(meter_id);
CREATE INDEX IF NOT EXISTS idx_readings_timestamp   ON meter_readings(timestamp);
CREATE INDEX IF NOT EXISTS idx_predictions_meter_id ON fraud_predictions(meter_id);
CREATE INDEX IF NOT EXISTS idx_predictions_risk      ON fraud_predictions(risk_level);
CREATE INDEX IF NOT EXISTS idx_blockchain_meter_id   ON blockchain_records(meter_id);
CREATE INDEX IF NOT EXISTS idx_blockchain_status     ON blockchain_records(blockchain_status);
