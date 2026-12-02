"""
services/blockchain_service.py
================================
Lazily connects to the blockchain client so the rest of the API still
works (readings, ML predictions, dashboard) even if the local Hardhat
node isn't running. Connection is only required for the blockchain-
specific endpoints, per spec section 27 (graceful error handling when
blockchain is unavailable).
"""
import os
from app.blockchain.blockchain_client import BlockchainClient
from app.config import settings


class BlockchainService:
    def __init__(self):
        self._client = None

    def get_client(self) -> BlockchainClient:
        if self._client is None:
            # Resolve relative to the project root (backend/app/services/../../../blockchain)
            # rather than the process's current working directory, so this works
            # regardless of where uvicorn is launched from.
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
            deployment_path = os.path.join(project_root, "blockchain", "deployment.json")
            self._client = BlockchainClient(
                rpc_url=settings.blockchain_rpc_url,
                deployment_path=deployment_path,
            )
        return self._client

    def is_available(self) -> bool:
        try:
            client = self.get_client()
            return client.w3.is_connected()
        except Exception:
            return False


blockchain_service = BlockchainService()
