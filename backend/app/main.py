import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.config import settings
from app.database import SessionLocal
from app.routes import meters, readings, ml, fraud, blockchain, dashboard
from app.services.blockchain_service import blockchain_service
from app.services.ml_service import ml_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("smart_meter_fraud_api")

app = FastAPI(title=settings.api_title, version=settings.api_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meters.router)
app.include_router(readings.router)
app.include_router(ml.router)
app.include_router(fraud.router)
app.include_router(blockchain.router)
app.include_router(dashboard.router)


@app.exception_handler(OperationalError)
async def db_unavailable_handler(request: Request, exc: OperationalError):
    logger.error(f"Database unavailable: {exc}")
    return JSONResponse(
        status_code=503,
        content={"detail": "Database is currently unavailable. Please try again shortly."},
    )


@app.exception_handler(IntegrityError)
async def db_integrity_handler(request: Request, exc: IntegrityError):
    logger.warning(f"Database integrity error: {exc}")
    return JSONResponse(
        status_code=409,
        content={"detail": "Request violates database integrity constraints."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error on {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )


@app.get("/")
def root():
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    checks = {"database": "unavailable", "ml": "unavailable", "blockchain": "unavailable"}

    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        logger.warning(f"Readiness DB check failed: {exc}")
    finally:
        db.close()

    try:
        if ml_service.is_ready():
            checks["ml"] = "ok"
    except Exception as exc:
        logger.warning(f"Readiness ML check failed: {exc}")

    if blockchain_service.is_available():
        checks["blockchain"] = "ok"

    core_ready = checks["database"] == "ok" and checks["ml"] == "ok"
    status_code = 200 if core_ready else 503
    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if core_ready else "degraded", "checks": checks},
    )
