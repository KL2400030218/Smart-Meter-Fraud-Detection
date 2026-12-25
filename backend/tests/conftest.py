"""
Isolated pytest fixtures for GridWatch backend & ML tests.
Uses an in-memory SQLite database so the live PostgreSQL demo database is never touched.
"""
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ML_DIR = os.path.abspath(os.path.join(BACKEND_DIR, "..", "ml"))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
if ML_DIR not in sys.path:
    sys.path.insert(0, ML_DIR)

# Provide a dummy DATABASE_URL before importing app.database if .env is absent in CI
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
import app.main as main_module  # noqa: E402
from app.models.orm import Meter, MeterReading  # noqa: E402
from app.config import settings  # noqa: E402
from app.auth import _RATE_BUCKETS  # noqa: E402


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    # Seed isolated test meters and 48h of normal readings for M1001 & M1002
    base_ts = datetime(2025, 1, 28, 0, 0, tzinfo=timezone.utc)
    for mid, cid, kwh in [("M1001", "C20000", 0.8), ("M1002", "C20001", 1.5)]:
        session.add(Meter(
            meter_id=mid,
            consumer_id=cid,
            location="Test Grid",
            installation_date=datetime(2024, 1, 1).date(),
            status="ACTIVE",
        ))
        for h in range(48):
            session.add(MeterReading(
                meter_id=mid,
                timestamp=(base_ts + timedelta(hours=h)).replace(tzinfo=None),
                consumption_kwh=kwh,
                voltage=230.0,
                current=round((kwh * 1000) / 230.0, 2),
                power_factor=0.95,
            ))
    session.commit()

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    orig_session_local = main_module.SessionLocal
    app.dependency_overrides[get_db] = _override_get_db
    main_module.SessionLocal = TestingSessionLocal
    try:
        yield session
    finally:
        app.dependency_overrides.clear()
        main_module.SessionLocal = orig_session_local
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    orig_env = settings.environment
    orig_key = settings.api_key
    orig_tamper = settings.enable_dev_tamper
    orig_demo = settings.public_demo_mode
    orig_limit = settings.demo_rate_limit_per_min
    _RATE_BUCKETS.clear()
    try:
        yield TestClient(app)
    finally:
        settings.environment = orig_env
        settings.api_key = orig_key
        settings.enable_dev_tamper = orig_tamper
        settings.public_demo_mode = orig_demo
        settings.demo_rate_limit_per_min = orig_limit
        _RATE_BUCKETS.clear()
