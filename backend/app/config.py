
"""
Centralized application configuration.
Sensitive settings are loaded from environment variables.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    # Database
    database_url: str

    # Blockchain
    blockchain_rpc_url: str = "http://127.0.0.1:8545"
    blockchain_deployment_path: str = "../blockchain/deployment.json"

    # ML
    ml_model_dir: str = "../ml/models"

    # Risk thresholds
    risk_low_max: int = 30
    risk_medium_max: int = 70

    # CORS
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000"
    ]

    # App
    api_title: str = "Smart Meter Fraud Detection API"
    api_version: str = "1.0.0"
    environment: str = "development"
    enable_dev_tamper: bool = False
    api_key: str = ""
    public_demo_mode: bool = False
    demo_rate_limit_per_min: int = 20


settings = Settings()
