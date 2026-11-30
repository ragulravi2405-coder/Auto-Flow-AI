from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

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

DEFAULT_CORS_ORIGIN_REGEX = (
    r"^https://([a-zA-Z0-9-]+\.)?(onrender\.com|vercel\.app)$"
    r"|^http://(localhost|127\.0\.0\.1)(:\d+)?$"
)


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
        allow_origin_regex=DEFAULT_CORS_ORIGIN_REGEX,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(PyMongoError)
    async def pymongo_exception_handler(_request: Request, exc: PyMongoError):
        logger.error("MongoDB operation failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    "Database is currently unreachable. Verify MONGODB_URI in Render "
                    "and ensure MongoDB Atlas Network Access allows 0.0.0.0/0."
                )
            },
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
        uri = (settings.MONGODB_URI or "").strip()
        uri_is_valid_remote = (
            bool(uri)
            and not uri.startswith("mongodb://localhost")
            and "example.mongodb.net" not in uri
            and "<username>" not in uri
        )
        groq_key = (settings.GROQ_API_KEY or "").strip()
        ai_is_real = bool(groq_key) and not groq_key.startswith("your-")
        return {
            "status": "healthy" if db_ok else "degraded",
            "database": "connected" if db_ok else "unreachable",
            "database_error": None if db_ok else db_manager.last_error,
            "mongodb_uri_configured": uri_is_valid_remote,
            "ai_configured": ai_is_real,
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
