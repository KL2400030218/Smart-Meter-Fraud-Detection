import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_demo_or_api_key
from app.database import get_db
from app.models.orm import Meter, MeterReading, FraudPrediction
from app.schemas.schemas import PredictRequest, PredictResponse, ModelMetrics
from app.services.ml_service import ml_service

router = APIRouter(prefix="/api", tags=["Machine Learning"])

HISTORY_WINDOW_HOURS = 72  # enough history for rolling-window features


@router.post("/predict", response_model=PredictResponse, dependencies=[Depends(require_demo_or_api_key)])
def predict(payload: PredictRequest, db: Session = Depends(get_db)):
    meter = db.query(Meter).filter(Meter.meter_id == payload.meter_id).first()
    if not meter:
        raise HTTPException(status_code=404, detail=f"Meter '{payload.meter_id}' not found")

    # Pull recent history for rolling-window features (identical transform to training)
    history = (
        db.query(MeterReading)
        .filter(MeterReading.meter_id == payload.meter_id)
        .order_by(MeterReading.timestamp.desc())
        .limit(HISTORY_WINDOW_HOURS)
        .all()
    )
    history_df = pd.DataFrame([{
        "meter_id": h.meter_id, "timestamp": h.timestamp,
        "consumption_kwh": float(h.consumption_kwh), "voltage": float(h.voltage),
        "current": float(h.current), "power_factor": float(h.power_factor),
    } for h in reversed(history)])

    reading = {
        "meter_id": payload.meter_id, "timestamp": payload.timestamp,
        "consumption_kwh": payload.consumption_kwh, "voltage": payload.voltage,
        "current": payload.current, "power_factor": payload.power_factor,
    }

    try:
        result = ml_service.score_reading(reading, history_df, payload.meter_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="ML model is not available. Train the model first (ml/train.py).")

    # Persist the source reading + the prediction
    reading_row = MeterReading(
        meter_id=payload.meter_id, timestamp=payload.timestamp,
        consumption_kwh=payload.consumption_kwh, voltage=payload.voltage,
        current=payload.current, power_factor=payload.power_factor,
    )
    db.add(reading_row)
    db.flush()  # get reading_row.id without committing yet

    prediction_row = FraudPrediction(
        meter_id=payload.meter_id,
        reading_id=reading_row.id,
        fraud_probability=result["fraud_probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        prediction=result["prediction"],
        model_version=result["model_version"],
        explanation=result["explanation"],
    )
    db.add(prediction_row)
    db.commit()
    db.refresh(prediction_row)

    return PredictResponse(
        fraud_prediction_id=prediction_row.id,
        meter_id=payload.meter_id,
        fraud_probability=result["fraud_probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        prediction=result["prediction"],
        model_version=result["model_version"],
        explanation=result["explanation"],
        blockchain_decision=result["blockchain_decision"],
    )


@router.get("/model/metrics", response_model=ModelMetrics)
def model_metrics():
    try:
        return ml_service.get_metrics()
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Model metrics not available. Run ml/train.py first.")


@router.get("/model/features")
def model_features():
    try:
        return {"feature_columns": ml_service.get_feature_columns()}
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Model metrics not available. Run ml/train.py first.")
