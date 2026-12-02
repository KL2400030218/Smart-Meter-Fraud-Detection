from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.orm import Meter, MeterReading, FraudPrediction, BlockchainRecord
from app.schemas.schemas import DashboardStatistics

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/statistics", response_model=DashboardStatistics)
def statistics(db: Session = Depends(get_db)):
    total_meters = db.query(func.count(Meter.id)).scalar() or 0
    total_readings = db.query(func.count(MeterReading.id)).scalar() or 0
    normal_readings = db.query(func.count(FraudPrediction.id)).filter(
        FraudPrediction.prediction == "NORMAL"
    ).scalar() or 0
    suspicious_readings = db.query(func.count(FraudPrediction.id)).filter(
        FraudPrediction.prediction == "SUSPICIOUS"
    ).scalar() or 0
    high_risk_meters = db.query(func.count(func.distinct(FraudPrediction.meter_id))).filter(
        FraudPrediction.risk_level == "HIGH"
    ).scalar() or 0
    blockchain_records = db.query(func.count(BlockchainRecord.id)).scalar() or 0
    verified_records = db.query(func.count(BlockchainRecord.id)).filter(
        BlockchainRecord.verification_status == "VERIFIED"
    ).scalar() or 0
    tampered_records = db.query(func.count(BlockchainRecord.id)).filter(
        BlockchainRecord.verification_status == "TAMPERED"
    ).scalar() or 0

    return DashboardStatistics(
        total_meters=total_meters,
        total_readings=total_readings,
        normal_readings=normal_readings,
        suspicious_readings=suspicious_readings,
        high_risk_meters=high_risk_meters,
        blockchain_records=blockchain_records,
        verified_records=verified_records,
        tampered_records=tampered_records,
    )
