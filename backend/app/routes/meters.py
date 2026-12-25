from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.auth import require_api_key
from app.database import get_db
from app.models.orm import Meter, MeterReading, FraudPrediction
from app.schemas.schemas import MeterCreate, MeterOut

router = APIRouter(prefix="/api/meters", tags=["Meters"])


@router.get("", response_model=list[MeterOut])
def list_meters(db: Session = Depends(get_db)):
    meters = db.query(Meter).all()
    out = []
    for m in meters:
        latest_reading = (
            db.query(MeterReading)
            .filter(MeterReading.meter_id == m.meter_id)
            .order_by(MeterReading.timestamp.desc())
            .first()
        )
        latest_prediction = (
            db.query(FraudPrediction)
            .filter(FraudPrediction.meter_id == m.meter_id)
            .order_by(FraudPrediction.created_at.desc())
            .first()
        )
        out.append(MeterOut(
            meter_id=m.meter_id,
            consumer_id=m.consumer_id,
            location=m.location,
            installation_date=m.installation_date,
            status=m.status,
            latest_consumption=float(latest_reading.consumption_kwh) if latest_reading else None,
            risk_level=latest_prediction.risk_level if latest_prediction else None,
        ))
    return out


@router.get("/{meter_id}", response_model=MeterOut)
def get_meter(meter_id: str, db: Session = Depends(get_db)):
    m = db.query(Meter).filter(Meter.meter_id == meter_id).first()
    if not m:
        raise HTTPException(status_code=404, detail=f"Meter '{meter_id}' not found")
    latest_reading = (
        db.query(MeterReading)
        .filter(MeterReading.meter_id == meter_id)
        .order_by(MeterReading.timestamp.desc())
        .first()
    )
    latest_prediction = (
        db.query(FraudPrediction)
        .filter(FraudPrediction.meter_id == meter_id)
        .order_by(FraudPrediction.created_at.desc())
        .first()
    )
    return MeterOut(
        meter_id=m.meter_id,
        consumer_id=m.consumer_id,
        location=m.location,
        installation_date=m.installation_date,
        status=m.status,
        latest_consumption=float(latest_reading.consumption_kwh) if latest_reading else None,
        risk_level=latest_prediction.risk_level if latest_prediction else None,
    )


@router.post("", response_model=MeterOut, status_code=201, dependencies=[Depends(require_api_key)])
def create_meter(payload: MeterCreate, db: Session = Depends(get_db)):
    existing = db.query(Meter).filter(Meter.meter_id == payload.meter_id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Meter '{payload.meter_id}' already exists")
    m = Meter(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return MeterOut(
        meter_id=m.meter_id, consumer_id=m.consumer_id, location=m.location,
        installation_date=m.installation_date, status=m.status,
        latest_consumption=None, risk_level=None,
    )
