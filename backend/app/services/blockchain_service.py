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
        self._deployment_mtime = None

    def _deployment_path(self) -> str:
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        return os.path.join(project_root, "blockchain", "deployment.json")

    def get_client(self) -> BlockchainClient:
        deployment_path = self._deployment_path()
        mtime = os.path.getmtime(deployment_path) if os.path.exists(deployment_path) else None
        needs_reload = (
            self._client is None
            or self._deployment_mtime != mtime
            or not self._client.w3.is_connected()
        )
        if needs_reload:
            self._client = BlockchainClient(
                rpc_url=settings.blockchain_rpc_url,
                deployment_path=deployment_path,
            )
            self._deployment_mtime = mtime
        return self._client

    def is_available(self) -> bool:
        try:
            client = self.get_client()
            return client.w3.is_connected()
        except Exception:
            return False


blockchain_service = BlockchainService()
