from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.orm import FraudPrediction, BlockchainRecord
from app.schemas.schemas import FraudRecordOut

router = APIRouter(prefix="/api/fraud-records", tags=["Fraud Records"])


class DevTamperRequest(BaseModel):
    risk_score: int
    risk_level: str
    prediction: str
    fraud_probability: float


@router.get("", response_model=list[FraudRecordOut])
def list_fraud_records(
    risk_level: str | None = None,
    prediction: str | None = None,
    meter_id: str | None = None,
    limit: int = 200,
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


@router.patch("/{fraud_id}/dev-tamper", response_model=FraudRecordOut)
def dev_tamper_record(fraud_id: int, payload: DevTamperRequest, db: Session = Depends(get_db)):
    """
    DEVELOPMENT-ONLY endpoint (spec section 19). Directly modifies a
    fraud_predictions row in PostgreSQL to simulate an attacker/insider
    tampering with the database AFTER it was recorded on the blockchain.
    This does NOT touch the blockchain — it exists purely so
    GET /api/blockchain/verify/{fraud_id} can demonstrate a genuine hash
    mismatch (TAMPERED) rather than a hard-coded result.

    This endpoint must never be exposed in a production deployment.
    """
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
