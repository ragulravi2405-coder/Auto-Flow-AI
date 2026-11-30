"""ASGI entry-point shim re-exporting the FastAPI app for `uvicorn main:app`."""

from app.main import app

__all__ = ["app"]
