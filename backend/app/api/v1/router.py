from fastapi import APIRouter

from app.api.v1 import (
    auth,
    health,
    ingest,
    metrics,
    reporting,
    servers,
    sse,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(servers.router)
api_v1_router.include_router(ingest.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(reporting.router)
api_v1_router.include_router(sse.router)
