import hmac
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.db.session import close_redis_client, engine

settings = get_settings()

STATE_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PATHS = {
    f"{settings.API_V1_PREFIX}/ingest/metrics",
    f"{settings.API_V1_PREFIX}/auth/login",
}


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_redis_client()
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="0.1.0",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", settings.CSRF_HEADER_NAME],
    )

    @app.middleware("http")
    async def cookie_csrf_and_security_headers_middleware(
        request: Request, call_next
    ):
        # Enforce Double-Submit Cookie CSRF on state-changing requests carrying auth cookies.
        # Agent telemetry ingestion (/api/v1/ingest/metrics) is strictly HMAC-authenticated and exempt.
        path = request.url.path.rstrip("/") or "/"
        if request.method in STATE_MUTATING_METHODS and path not in CSRF_EXEMPT_PATHS:
            has_session_cookie = bool(
                request.cookies.get(settings.ACCESS_COOKIE_NAME)
                or request.cookies.get(settings.REFRESH_COOKIE_NAME)
            )
            if has_session_cookie:
                csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
                csrf_header = request.headers.get(settings.CSRF_HEADER_NAME)
                if (
                    not csrf_cookie
                    or not csrf_header
                    or not hmac.compare_digest(csrf_cookie, csrf_header)
                ):
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={"detail": "CSRF token missing or invalid"},
                    )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
