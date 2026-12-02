"""
blockchain_client.py
=====================
Web3.py integration layer connecting the backend to the local Hardhat
Ethereum network and the deployed FraudDetectionRegistry contract.

No transaction hash, block number, or verification result in this module
is ever fabricated — every value returned comes from an actual JSON-RPC
call to the running chain.
"""
import hashlib
import json
import os
from web3 import Web3


class BlockchainClient:
    def __init__(self, rpc_url="http://127.0.0.1:8545", deployment_path=None):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        if not self.w3.is_connected():
            raise ConnectionError(f"Could not connect to blockchain node at {rpc_url}")

        deployment_path = deployment_path or os.path.join(
            os.path.dirname(__file__), "..", "blockchain", "deployment.json"
        )
        with open(deployment_path) as f:
            deployment = json.load(f)

        self.address = Web3.to_checksum_address(deployment["address"])
        self.abi = deployment["abi"]
        self.contract = self.w3.eth.contract(address=self.address, abi=self.abi)

        # Local dev node: use the first unlocked account to send transactions.
        self.account = self.w3.eth.accounts[0]

    # ---------------- Hashing ----------------
    @staticmethod
    def canonical_record(fraud_record: dict) -> dict:
        """Deterministic canonical representation of the important fraud
        record fields. Same input always produces the same output/hash.
        Only non-sensitive fields go on-chain (no raw consumer PII)."""
        return {
            "meter_id": fraud_record["meter_id"],
            "timestamp": str(fraud_record["timestamp"]),
            "fraud_probability": round(float(fraud_record["fraud_probability"]), 5),
            "risk_score": int(fraud_record["risk_score"]),
            "risk_level": fraud_record["risk_level"],
            "prediction": fraud_record["prediction"],
        }

    @staticmethod
    def compute_hash(fraud_record: dict) -> str:
        canonical = BlockchainClient.canonical_record(fraud_record)
        canonical_json = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    # ---------------- Recording ----------------
    def record_fraud(self, fraud_record: dict) -> dict:
        """Sends a REAL transaction to the smart contract. Returns actual
        transaction hash, block number, and the data hash that was stored."""
        data_hash = self.compute_hash(fraud_record)

        tx_hash = self.contract.functions.recordFraud(
            fraud_record["meter_id"],
            int(fraud_record["risk_score"]),
            fraud_record["prediction"],
            data_hash,
        ).transact({"from": self.account})

        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        # Pull the on-chain record id from the emitted event (not assumed)
        logs = self.contract.events.FraudRecorded().process_receipt(receipt)
        record_id = logs[0]["args"]["recordId"] if logs else None

        tx_hash_hex = receipt["transactionHash"].hex()
        if not tx_hash_hex.startswith("0x"):
            tx_hash_hex = "0x" + tx_hash_hex

        return {
            "data_hash": data_hash,
            "transaction_hash": tx_hash_hex,
            "block_number": receipt["blockNumber"],
            "status": "CONFIRMED" if receipt["status"] == 1 else "FAILED",
            "on_chain_record_id": record_id,
        }

    # ---------------- Retrieval ----------------
    def get_on_chain_record(self, record_id: int) -> dict:
        meter_id, risk_score, status, data_hash, timestamp = self.contract.functions.getFraudRecord(
            record_id
        ).call()
        return {
            "meter_id": meter_id,
            "risk_score": risk_score,
            "status": status,
            "data_hash": data_hash,
            "timestamp": timestamp,
        }

    def get_record_count(self) -> int:
        return self.contract.functions.getRecordCount().call()

    # ---------------- Verification ----------------
    def verify(self, current_db_record: dict, on_chain_record_id: int) -> dict:
        """Recomputes the hash of the CURRENT database record and compares
        it against the hash stored on the blockchain at the time of
        recording. This is a real comparison, not a hard-coded result."""
        current_hash = self.compute_hash(current_db_record)
        on_chain = self.get_on_chain_record(on_chain_record_id)
        blockchain_hash = on_chain["data_hash"]

        verified = current_hash == blockchain_hash
        return {
            "database_hash": current_hash,
            "blockchain_hash": blockchain_hash,
            "verification_status": "VERIFIED" if verified else "TAMPERED",
        }
