"""
models/orm.py
=============
SQLAlchemy ORM models, mirroring database/schema.sql exactly.
"""
from sqlalchemy import (
    Column, Integer, String, Numeric, TIMESTAMP, ForeignKey, CheckConstraint,
    func, BigInteger, JSON,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class Meter(Base):
    __tablename__ = "meters"

    id = Column(Integer, primary_key=True)
    meter_id = Column(String(20), unique=True, nullable=False, index=True)
    consumer_id = Column(String(50), nullable=False)
    location = Column(String(150), nullable=False)
    installation_date = Column(TIMESTAMP, nullable=False)
    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(TIMESTAMP, server_default=func.now())

    readings = relationship("MeterReading", back_populates="meter", cascade="all, delete-orphan")


class MeterReading(Base):
    __tablename__ = "meter_readings"

    id = Column(Integer, primary_key=True)
    meter_id = Column(String(20), ForeignKey("meters.meter_id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(TIMESTAMP, nullable=False, index=True)
    consumption_kwh = Column(Numeric(10, 4), nullable=False)
    voltage = Column(Numeric(6, 2), nullable=False)
    current = Column(Numeric(6, 2), nullable=False)
    power_factor = Column(Numeric(4, 3), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    meter = relationship("Meter", back_populates="readings")


class FraudPrediction(Base):
    __tablename__ = "fraud_predictions"
    __table_args__ = (
        CheckConstraint("risk_score BETWEEN 0 AND 100", name="risk_score_range"),
        CheckConstraint("risk_level IN ('LOW','MEDIUM','HIGH')", name="risk_level_valid"),
        CheckConstraint("prediction IN ('NORMAL','SUSPICIOUS')", name="prediction_valid"),
    )

    id = Column(Integer, primary_key=True)
    meter_id = Column(String(20), ForeignKey("meters.meter_id", ondelete="CASCADE"), nullable=False, index=True)
    reading_id = Column(Integer, ForeignKey("meter_readings.id", ondelete="SET NULL"), nullable=True)
    fraud_probability = Column(Numeric(6, 5), nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(10), nullable=False)
    prediction = Column(String(20), nullable=False)
    model_version = Column(String(30), nullable=False)
    explanation = Column(JSON().with_variant(JSONB(), "postgresql"))
    created_at = Column(TIMESTAMP, server_default=func.now())

    blockchain_record = relationship("BlockchainRecord", back_populates="fraud_prediction", uselist=False)


class BlockchainRecord(Base):
    __tablename__ = "blockchain_records"
    __table_args__ = (
        CheckConstraint("blockchain_status IN ('PENDING','CONFIRMED','FAILED','STALE')", name="blockchain_status_valid"),
        CheckConstraint("verification_status IN ('UNVERIFIED','VERIFIED','TAMPERED')", name="verification_status_valid"),
    )

    id = Column(Integer, primary_key=True)
    fraud_prediction_id = Column(Integer, ForeignKey("fraud_predictions.id", ondelete="CASCADE"), unique=True, nullable=False)
    meter_id = Column(String(20), nullable=False, index=True)
    data_hash = Column(String(64), nullable=False)  # VARCHAR — must match schema.sql exactly
    transaction_hash = Column(String(66))  # VARCHAR — CHAR would pad with trailing spaces
    block_number = Column(BigInteger)
    blockchain_status = Column(String(20), nullable=False, default="PENDING", index=True)
    verification_status = Column(String(20), default="UNVERIFIED")
    on_chain_record_id = Column(Integer)  # id returned by the smart contract, needed for re-verification
    chain_id = Column(String(20))
    contract_address = Column(String(42))
    deployment_id = Column(String(64))
    created_at = Column(TIMESTAMP, server_default=func.now())

    fraud_prediction = relationship("FraudPrediction", back_populates="blockchain_record")
