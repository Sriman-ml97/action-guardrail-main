import platform
import time

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from app.core.config import settings
from app.core.metrics import metrics
from app.core.ready import readiness
from app.schemas.response import HealthResponse

router = APIRouter(tags=["Health"])

START_TIME = time.time()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check endpoint",
    description="Returns the current health status of the API, including version, environment, and uptime.",
    responses={
        200: {"description": "Service is healthy"},
    },
)
def health():
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        environment=settings.app_env,
        uptime_seconds=round(time.time() - START_TIME),
    )


@router.get(
    "/ready",
    summary="Readiness check endpoint",
    description="Returns the readiness status of all dependencies (database, policy engine, LLM provider).",
)
def ready():
    return {
        "status": "ready",
        "checks": {
            "database": readiness.database,
            "policy_engine": readiness.policy_engine,
            "llm_provider": readiness.llm_provider,
            "configuration": readiness.configuration,
        },
    }


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    summary="Prometheus metrics endpoint",
    description="Returns application metrics in Prometheus text format for scraping.",
)
def metrics_endpoint():
    return PlainTextResponse(content=metrics.generate_prometheus())


@router.get(
    "/ping",
    summary="Simple ping endpoint",
    description="Basic connectivity check.",
)
def ping():
    return {"ping": "pong"}
