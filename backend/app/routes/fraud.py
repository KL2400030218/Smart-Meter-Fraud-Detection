from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.auth import require_api_key
from app.config import settings
from app.database import get_db
from app.models.orm import FraudPrediction, BlockchainRecord
from app.schemas.schemas import FraudRecordOut

router = APIRouter(prefix="/api/fraud-records", tags=["Fraud Records"])


class DevTamperRequest(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    prediction: Literal["NORMAL", "SUSPICIOUS"]
    fraud_probability: float = Field(ge=0.0, le=1.0)


@router.get("", response_model=list[FraudRecordOut])
def list_fraud_records(
    risk_level: str | None = None,
    prediction: str | None = None,
    meter_id: str | None = None,
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(FraudPrediction)
    if risk_level:
        q = q.filter(FraudPrediction.risk_level == risk_level.upper())
    if prediction:
        q = q.filter(FraudPrediction.prediction == prediction.upper())
    if meter_id:
        q = q.filter(FraudPrediction.meter_id == meter_id)
    return q.order_by(FraudPrediction.created_at.desc()).limit(limit).all()


@router.get("/high-risk", response_model=list[FraudRecordOut])
def high_risk_records(db: Session = Depends(get_db)):
    return (
        db.query(FraudPrediction)
        .filter(FraudPrediction.risk_level == "HIGH")
        .order_by(FraudPrediction.created_at.desc())
        .all()
    )


@router.get("/{fraud_id}", response_model=FraudRecordOut)
def get_fraud_record(fraud_id: int, db: Session = Depends(get_db)):
    record = db.query(FraudPrediction).filter(FraudPrediction.id == fraud_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Fraud record {fraud_id} not found")
    return record


@router.patch("/{fraud_id}/dev-tamper", response_model=FraudRecordOut, dependencies=[Depends(require_api_key)])
def dev_tamper_record(fraud_id: int, payload: DevTamperRequest, db: Session = Depends(get_db)):
    """
    DEVELOPMENT-ONLY endpoint (spec section 19). Disabled by default;
    requires ENABLE_DEV_TAMPER=true in controlled local testing.
    """
    if not settings.enable_dev_tamper:
        raise HTTPException(
            status_code=403,
            detail="dev-tamper endpoint is disabled. Set ENABLE_DEV_TAMPER=true for local testing.",
        )
    record = db.query(FraudPrediction).filter(FraudPrediction.id == fraud_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Fraud record {fraud_id} not found")

    record.risk_score = payload.risk_score
    record.risk_level = payload.risk_level
    record.prediction = payload.prediction
    record.fraud_probability = payload.fraud_probability
    db.commit()
    db.refresh(record)
    return record
