from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.database import get_db
from app.models.orm import Meter, MeterReading
from app.schemas.schemas import ReadingCreate, ReadingOut

router = APIRouter(prefix="/api/readings", tags=["Readings"])


@router.get("/{meter_id}", response_model=list[ReadingOut])
def get_readings(meter_id: str, limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)):
    meter = db.query(Meter).filter(Meter.meter_id == meter_id).first()
    if not meter:
        raise HTTPException(status_code=404, detail=f"Meter '{meter_id}' not found")
    readings = (
        db.query(MeterReading)
        .filter(MeterReading.meter_id == meter_id)
        .order_by(MeterReading.timestamp.desc())
        .limit(limit)
        .all()
    )
    return readings


@router.post("", response_model=ReadingOut, status_code=201, dependencies=[Depends(require_api_key)])
def create_reading(payload: ReadingCreate, db: Session = Depends(get_db)):
    meter = db.query(Meter).filter(Meter.meter_id == payload.meter_id).first()
    if not meter:
        raise HTTPException(status_code=404, detail=f"Meter '{payload.meter_id}' not found")
    reading = MeterReading(**payload.model_dump())
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
