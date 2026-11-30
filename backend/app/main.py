from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.activity import router as activity_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.emails import router as emails_router
from app.api.tasks import router as tasks_router
from app.api.workflows import router as workflows_router
from app.config import get_settings
from app.database import db_manager
from app.utils.logger import get_logger

logger = get_logger("autoflow.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    logger.info("Starting %s (%s mode)...", settings.APP_NAME, settings.APP_ENV)
    await db_manager.connect()
    yield
    await db_manager.disconnect()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description="Intelligent Business Workflow Automation Platform API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/", tags=["Health"])
    async def root():
        return {
            "service": settings.APP_NAME,
            "status": "running",
            "docs": "/docs",
        }

    @app.get("/health", tags=["Health"])
    async def health_check():
        db_ok = await db_manager.ping()
        return {
            "status": "healthy" if db_ok else "degraded",
            "database": "connected" if db_ok else "unreachable",
            "ai_configured": bool(settings.GROQ_API_KEY),
            "environment": settings.APP_ENV,
        }

    app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(emails_router, prefix=settings.API_V1_PREFIX)
    app.include_router(documents_router, prefix=settings.API_V1_PREFIX)
    app.include_router(workflows_router, prefix=settings.API_V1_PREFIX)
    app.include_router(tasks_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)
    app.include_router(activity_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
