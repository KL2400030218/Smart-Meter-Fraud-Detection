import hashlib
import json
from unittest.mock import patch

from app.config import settings


class FakeBlockchainClient:
    """In-memory stand-in for BlockchainClient to test API & stale-record flows."""

    def __init__(self, deployment_id="dep-1", chain_id="31337", address="0xFakeContract"):
        self.chain_id = chain_id
        self.address = address
        self.deployment_id = deployment_id
        self.records = []

    @staticmethod
    def compute_hash(fraud_record: dict) -> str:
        canonical = {
            "meter_id": fraud_record["meter_id"],
            "timestamp": str(fraud_record["timestamp"]),
            "fraud_probability": round(float(fraud_record["fraud_probability"]), 5),
            "risk_score": int(fraud_record["risk_score"]),
            "risk_level": fraud_record["risk_level"],
            "prediction": fraud_record["prediction"],
        }
        return hashlib.sha256(
            json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    def record_fraud(self, fraud_record: dict) -> dict:
        data_hash = self.compute_hash(fraud_record)
        rec_id = len(self.records)
        self.records.append({
            "meter_id": fraud_record["meter_id"],
            "risk_score": int(fraud_record["risk_score"]),
            "status": fraud_record["prediction"],
            "data_hash": data_hash,
        })
        return {
            "data_hash": data_hash,
            "transaction_hash": "0x" + f"{rec_id + 1:064x}",
            "block_number": rec_id + 1,
            "status": "CONFIRMED",
            "on_chain_record_id": rec_id,
            "chain_id": self.chain_id,
            "contract_address": self.address,
            "deployment_id": self.deployment_id,
        }

    def verify_record_identity(self, db_record) -> tuple[bool, str]:
        if db_record.deployment_id and db_record.deployment_id != self.deployment_id:
            return False, "Stale blockchain record: deployment mismatch."
        if db_record.on_chain_record_id is None or db_record.on_chain_record_id >= len(self.records):
            return False, "Stale blockchain record: on-chain record not found."
        return True, "ok"

    def verify(self, current_db_record: dict, on_chain_record_id: int) -> dict:
        current_hash = self.compute_hash(current_db_record)
        chain_hash = self.records[on_chain_record_id]["data_hash"]
        return {
            "database_hash": current_hash,
            "blockchain_hash": chain_hash,
            "verification_status": "VERIFIED" if current_hash == chain_hash else "TAMPERED",
        }


def test_health_and_readiness(client):
    assert client.get("/health").status_code == 200
    with patch("app.main.blockchain_service.is_available", return_value=False):
        r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["ml"] == "ok"
    assert body["checks"]["blockchain"] == "unavailable"


def test_input_validation_bounds(client):
    # Negative consumption rejected
    r1 = client.post("/api/predict", json={
        "meter_id": "M1001", "timestamp": "2025-01-30T10:00:00Z",
        "consumption_kwh": -1.0, "voltage": 230.0, "current": 3.5, "power_factor": 0.95,
    })
    assert r1.status_code == 422

    # Invalid meter status rejected
    r2 = client.post("/api/meters", json={
        "meter_id": "M9001", "consumer_id": "C9001", "location": "Test",
        "installation_date": "2025-01-01", "status": "INVALID_STATUS",
    })
    assert r2.status_code == 422

    # Excessive query limit rejected
    assert client.get("/api/readings/M1001?limit=9999").status_code == 422
    assert client.get("/api/fraud-records?limit=9999").status_code == 422


def test_api_key_and_public_demo_auth(client):
    settings.api_key = "super-secret-admin-key"
    settings.environment = "production"

    # Admin write routes require X-API-Key
    r_no_key = client.post("/api/meters", json={
        "meter_id": "M9002", "consumer_id": "C9002", "location": "Test",
        "installation_date": "2025-01-01", "status": "ACTIVE",
    })
    assert r_no_key.status_code == 401

    r_with_key = client.post(
        "/api/meters",
        headers={"X-API-Key": "super-secret-admin-key"},
        json={
            "meter_id": "M9002", "consumer_id": "C9002", "location": "Test",
            "installation_date": "2025-01-01", "status": "ACTIVE",
        },
    )
    assert r_with_key.status_code == 201

    # Public demo mode allows rate-limited /api/predict without admin key
    settings.public_demo_mode = True
    settings.demo_rate_limit_per_min = 2
    payload = {
        "meter_id": "M1001", "timestamp": "2025-01-30T10:00:00Z",
        "consumption_kwh": 0.8, "voltage": 230.0, "current": 3.5, "power_factor": 0.95,
    }
    assert client.post("/api/predict", json=payload).status_code == 200
    assert client.post("/api/predict", json=payload).status_code == 200
    assert client.post("/api/predict", json=payload).status_code == 429

    # Blockchain recording stays protected behind X-API-Key even in public_demo_mode
    assert client.post("/api/blockchain/record/1").status_code == 401

    # Status endpoint reports graceful degradation when node is unavailable
    with patch("app.routes.blockchain.blockchain_service.is_available", return_value=False):
        st = client.get("/api/blockchain/status")
        assert st.status_code == 200
        assert st.json()["available"] is False
        assert st.json()["mode"] == "unavailable"

    # Production fail-closed when API_KEY is empty and public_demo_mode is False
    settings.api_key = ""
    settings.public_demo_mode = False
    assert client.post("/api/predict", json=payload).status_code == 503


def test_predict_normal_and_suspicious(client):
    r_norm = client.post("/api/predict", json={
        "meter_id": "M1001", "timestamp": "2025-01-30T10:00:00Z",
        "consumption_kwh": 0.8, "voltage": 230.0, "current": 3.5, "power_factor": 0.95,
    })
    assert r_norm.status_code == 200
    assert r_norm.json()["prediction"] == "NORMAL"

    r_susp = client.post("/api/predict", json={
        "meter_id": "M1002", "timestamp": "2025-01-30T11:00:00Z",
        "consumption_kwh": 0.05, "voltage": 192.0, "current": 18.5, "power_factor": 0.65,
    })
    assert r_susp.status_code == 200
    assert r_susp.json()["prediction"] == "SUSPICIOUS"
    assert r_susp.json()["risk_level"] == "HIGH"


def test_blockchain_verify_tamper_and_stale_handling(client):
    r_susp = client.post("/api/predict", json={
        "meter_id": "M1002", "timestamp": "2025-01-30T11:00:00Z",
        "consumption_kwh": 0.05, "voltage": 192.0, "current": 18.5, "power_factor": 0.65,
    })
    fid = r_susp.json()["fraud_prediction_id"]

    # dev-tamper disabled by default
    assert client.patch(f"/api/fraud-records/{fid}/dev-tamper", json={
        "risk_score": 10, "risk_level": "LOW", "prediction": "NORMAL", "fraud_probability": 0.1,
    }).status_code == 403

    fake_chain = FakeBlockchainClient(deployment_id="dep-1")
    with patch("app.routes.blockchain.blockchain_service.get_client", return_value=fake_chain):
        rec = client.post(f"/api/blockchain/record/{fid}")
        assert rec.status_code == 201
        assert rec.json()["blockchain_status"] == "CONFIRMED"

        ver1 = client.get(f"/api/blockchain/verify/{fid}")
        assert ver1.status_code == 200
        assert ver1.json()["verification_status"] == "VERIFIED"

        # Enable dev-tamper explicitly and verify TAMPERED detection
        settings.enable_dev_tamper = True
        assert client.patch(f"/api/fraud-records/{fid}/dev-tamper", json={
            "risk_score": 10, "risk_level": "LOW", "prediction": "NORMAL", "fraud_probability": 0.1,
        }).status_code == 200

        ver2 = client.get(f"/api/blockchain/verify/{fid}")
        assert ver2.status_code == 200
        assert ver2.json()["verification_status"] == "TAMPERED"

    # Simulate Hardhat restart (new deployment_id) -> 409 and record marked STALE, not deleted
    restarted_chain = FakeBlockchainClient(deployment_id="dep-2")
    with patch("app.routes.blockchain.blockchain_service.get_client", return_value=restarted_chain):
        ver3 = client.get(f"/api/blockchain/verify/{fid}")
        assert ver3.status_code == 409

    records = client.get("/api/blockchain/records").json()
    assert len(records) == 1
    assert records[0]["blockchain_status"] == "STALE"
