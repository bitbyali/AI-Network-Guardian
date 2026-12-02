from fastapi import APIRouter

from app.api.v1 import (
    alerts,
    anomalies,
    assistant,
    auth,
    health,
    ingest,
    metrics,
    models,
    predictions,
    reports,
    servers,
    sse,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(servers.router)
api_v1_router.include_router(ingest.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(anomalies.router)
api_v1_router.include_router(models.router)
api_v1_router.include_router(alerts.router)
api_v1_router.include_router(predictions.router)
api_v1_router.include_router(assistant.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(sse.router)
