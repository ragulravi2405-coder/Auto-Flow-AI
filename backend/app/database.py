import re
from typing import Any, Dict, Optional
import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger("autoflow.database")


def _sanitize_error(exc: Exception) -> str:
    """Return a concise error summary with any URI credentials stripped."""
    msg = f"{type(exc).__name__}: {exc}"
    msg = re.sub(r"mongodb(?:\+srv)?://[^@\s]+@", "mongodb://<redacted>@", msg)
    return msg[:300]


class DatabaseManager:
    """Manages MongoDB Motor client lifecycle and collection indexes."""

    def __init__(self) -> None:
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.last_error: Optional[str] = None
        self._indexes_ensured: bool = False

    async def connect(self) -> None:
        """Initialize Motor client, verify connectivity, and ensure indexes."""
        settings = get_settings()
        uri = (settings.MONGODB_URI or "").strip()
        client_kwargs: Dict[str, Any] = {
            "serverSelectionTimeoutMS": 15000,
            "connectTimeoutMS": 15000,
            "socketTimeoutMS": 20000,
        }
        uri_lower = uri.lower()
        if "mongodb+srv://" in uri_lower or "ssl=true" in uri_lower or "tls=true" in uri_lower:
            client_kwargs["tlsCAFile"] = certifi.where()

        try:
            self.client = AsyncIOMotorClient(uri, **client_kwargs)
            self.db = self.client[settings.MONGODB_DB_NAME]
            await self.client.admin.command("ping")
            await self.ensure_indexes()
            self.last_error = None
            logger.info("Connected to MongoDB database '%s'.", settings.MONGODB_DB_NAME)
        except Exception as exc:
            self.last_error = _sanitize_error(exc)
            logger.warning(
                "MongoDB connection failed during startup (%s). Database operations will fail until MongoDB is reachable.",
                self.last_error,
            )

    async def disconnect(self) -> None:
        """Close the MongoDB client connection."""
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            self._indexes_ensured = False
            logger.info("Disconnected from MongoDB.")

    async def ping(self) -> bool:
        """Return True when MongoDB responds to ping."""
        if self.client is None:
            self.last_error = "Database client not initialized."
            return False
        try:
            await self.client.admin.command("ping")
            if not self._indexes_ensured:
                await self.ensure_indexes()
            self.last_error = None
            return True
        except Exception as exc:
            self.last_error = _sanitize_error(exc)
            return False

    async def ensure_indexes(self) -> None:
        """Create required indexes across collections."""
        if self.db is None:
            return
        await self.db.users.create_index([("email", ASCENDING)], unique=True)
        await self.db.emails.create_index([("created_at", DESCENDING)])
        await self.db.emails.create_index([("category", ASCENDING), ("urgency", ASCENDING)])
        await self.db.documents.create_index([("created_at", DESCENDING)])
        await self.db.workflows.create_index([("trigger_event", ASCENDING), ("is_active", ASCENDING)])
        await self.db.workflow_logs.create_index([("executed_at", DESCENDING)])
        await self.db.tasks.create_index([("status", ASCENDING), ("priority", ASCENDING)])
        await self.db.tasks.create_index([("due_date", ASCENDING)])
        await self.db.activity_logs.create_index([("created_at", DESCENDING)])
        self._indexes_ensured = True

    def get_database(self) -> AsyncIOMotorDatabase:
        if self.db is None:
            raise RuntimeError("Database has not been initialized.")
        return self.db


db_manager = DatabaseManager()


def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency returning the active database instance."""
    return db_manager.get_database()
