"""
schemas/schemas.py
===================
Pydantic models for request validation and response serialization.
"""
from datetime import date, datetime
from typing import Optional, Any, Literal
from pydantic import BaseModel, Field


# ---------------- Meters ----------------
class MeterCreate(BaseModel):
    meter_id: str = Field(min_length=1, max_length=20)
    consumer_id: str = Field(min_length=1, max_length=50)
    location: str = Field(min_length=1, max_length=150)
    installation_date: date
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"] = "ACTIVE"


class MeterOut(BaseModel):
    meter_id: str
    consumer_id: str
    location: str
    installation_date: date
    status: str
    latest_consumption: Optional[float] = None
    risk_level: Optional[str] = None

    class Config:
        from_attributes = True


# ---------------- Readings ----------------
class ReadingCreate(BaseModel):
    meter_id: str = Field(min_length=1, max_length=20)
    timestamp: datetime
    consumption_kwh: float = Field(ge=0.0, le=1000.0)
    voltage: float = Field(gt=0.0, le=500.0)
    current: float = Field(ge=0.0, le=500.0)
    power_factor: float = Field(ge=0.0, le=1.0)


class ReadingOut(BaseModel):
    id: int
    meter_id: str
    timestamp: datetime
    consumption_kwh: float
    voltage: float
    current: float
    power_factor: float

    class Config:
        from_attributes = True


# ---------------- ML / Fraud ----------------
class PredictRequest(BaseModel):
    meter_id: str = Field(min_length=1, max_length=20)
    timestamp: datetime
    consumption_kwh: float = Field(ge=0.0, le=1000.0)
    voltage: float = Field(gt=0.0, le=500.0)
    current: float = Field(ge=0.0, le=500.0)
    power_factor: float = Field(ge=0.0, le=1.0)


class PredictResponse(BaseModel):
    fraud_prediction_id: int
    meter_id: str
    fraud_probability: float
    risk_score: int
    risk_level: str
    prediction: str
    model_version: str
    explanation: dict
    blockchain_decision: dict


class FraudRecordOut(BaseModel):
    id: int
    meter_id: str
    fraud_probability: float
    risk_score: int
    risk_level: str
    prediction: str
    model_version: str
    explanation: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ModelMetrics(BaseModel):
    model_version: str
    training_samples: int
    test_samples: int
    feature_columns: list[str]
    selected_model: str
    results: dict[str, Any]
    feature_importance_random_forest: Optional[dict[str, float]] = None
    class_balance: dict[str, int]


# ---------------- Blockchain ----------------
class BlockchainRecordRequest(BaseModel):
    fraud_id: int


class BlockchainRecordOut(BaseModel):
    id: int
    fraud_prediction_id: int
    meter_id: str
    data_hash: str
    transaction_hash: Optional[str]
    block_number: Optional[int]
    blockchain_status: str
    verification_status: str
    chain_id: Optional[str] = None
    contract_address: Optional[str] = None
    deployment_id: Optional[str] = None

    class Config:
        from_attributes = True


class VerificationResult(BaseModel):
    fraud_id: int
    database_hash: str
    blockchain_hash: str
    verification_status: str


# ---------------- Dashboard ----------------
class DashboardStatistics(BaseModel):
    total_meters: int
    total_readings: int
    normal_readings: int
    suspicious_readings: int
    high_risk_meters: int
    blockchain_records: int
    verified_records: int
    tampered_records: int
