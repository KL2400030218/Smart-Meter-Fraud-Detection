from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.database import get_db
from app.models.orm import FraudPrediction, BlockchainRecord
from app.schemas.schemas import BlockchainRecordOut, VerificationResult
from app.services.blockchain_service import blockchain_service

router = APIRouter(prefix="/api/blockchain", tags=["Blockchain"])


@router.get("/status")
def blockchain_status():
    available = blockchain_service.is_available()
    return {
        "available": available,
        "mode": "connected" if available else "unavailable",
        "message": (
            "Blockchain registry node connected."
            if available
            else "Blockchain node unavailable — running in graceful degradation mode (ML, PostgreSQL, and read-only views remain operational)."
        ),
    }


@router.get("/records", response_model=list[BlockchainRecordOut])
def list_blockchain_records(db: Session = Depends(get_db)):
    return db.query(BlockchainRecord).order_by(BlockchainRecord.created_at.desc()).all()


@router.post("/record/{fraud_id}", response_model=BlockchainRecordOut, status_code=201, dependencies=[Depends(require_api_key)])
def record_on_blockchain(fraud_id: int, db: Session = Depends(get_db)):
    fraud = db.query(FraudPrediction).filter(FraudPrediction.id == fraud_id).first()
    if not fraud:
        raise HTTPException(status_code=404, detail=f"Fraud record {fraud_id} not found")

    existing = db.query(BlockchainRecord).filter(BlockchainRecord.fraud_prediction_id == fraud_id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Fraud record {fraud_id} is already recorded on-chain")

    fraud_record_dict = {
        "meter_id": fraud.meter_id,
        "timestamp": fraud.created_at,
        "fraud_probability": float(fraud.fraud_probability),
        "risk_score": fraud.risk_score,
        "risk_level": fraud.risk_level,
        "prediction": fraud.prediction,
    }

    try:
        client = blockchain_service.get_client()
        result = client.record_fraud(fraud_record_dict)
    except ConnectionError:
        raise HTTPException(status_code=503, detail="Blockchain node is unavailable. "
                                                      "Start the local Hardhat node and deploy the contract.")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Blockchain transaction failed: {e}")

    record = BlockchainRecord(
        fraud_prediction_id=fraud_id,
        meter_id=fraud.meter_id,
        data_hash=result["data_hash"],
        transaction_hash=result["transaction_hash"],
        block_number=result["block_number"],
        on_chain_record_id=result["on_chain_record_id"],
        chain_id=result["chain_id"],
        contract_address=result["contract_address"],
        deployment_id=result["deployment_id"],
        blockchain_status=result["status"],
        verification_status="UNVERIFIED",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/record/{id}", response_model=BlockchainRecordOut)
def get_blockchain_record(id: int, db: Session = Depends(get_db)):
    record = db.query(BlockchainRecord).filter(BlockchainRecord.id == id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Blockchain record {id} not found")
    return record


@router.get("/verify/{fraud_id}", response_model=VerificationResult)
def verify_record(fraud_id: int, db: Session = Depends(get_db)):
    fraud = db.query(FraudPrediction).filter(FraudPrediction.id == fraud_id).first()
    if not fraud:
        raise HTTPException(status_code=404, detail=f"Fraud record {fraud_id} not found")

    record = db.query(BlockchainRecord).filter(BlockchainRecord.fraud_prediction_id == fraud_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Fraud record {fraud_id} has not been recorded on-chain yet")

    # Recreate the CURRENT database record (reflects any tampering since recording)
    current_record_dict = {
        "meter_id": fraud.meter_id,
        "timestamp": fraud.created_at,
        "fraud_probability": float(fraud.fraud_probability),
        "risk_score": fraud.risk_score,
        "risk_level": fraud.risk_level,
        "prediction": fraud.prediction,
    }

    try:
        client = blockchain_service.get_client()
        identity_ok, reason = client.verify_record_identity(record)
        if not identity_ok:
            if record.blockchain_status != "STALE":
                record.blockchain_status = "STALE"
                db.commit()
            raise HTTPException(status_code=409, detail=reason)
        result = client.verify(current_record_dict, record.on_chain_record_id)
    except HTTPException:
        raise
    except ConnectionError:
        raise HTTPException(status_code=503, detail="Blockchain node is unavailable.")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Verification failed: {e}")

    # Persist the actual (never hard-coded) verification result
    record.verification_status = result["verification_status"]
    db.commit()

    return VerificationResult(
        fraud_id=fraud_id,
        database_hash=result["database_hash"],
        blockchain_hash=result["blockchain_hash"],
        verification_status=result["verification_status"],
    )
