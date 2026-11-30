from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.database import get_db
from app.schemas.analytics import (
    AIReportResponse,
    AnalyticsActivityResponse,
    OverviewMetrics,
)
from app.services.analytics_service import AnalyticsService
from app.utils.seed import seed_demo_workspace

router = APIRouter(prefix="/analytics", tags=["AI Business Analytics"])


@router.get("/overview", response_model=OverviewMetrics)
async def get_analytics_overview(
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_overview()


@router.get("/activity", response_model=AnalyticsActivityResponse)
async def get_analytics_activity(
    days: int = Query(default=7, ge=1, le=30),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_activity_breakdown(days=days)


@router.get("/reports", response_model=AIReportResponse)
async def get_ai_business_report(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.generate_ai_report(
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.post("/seed-demo")
async def seed_demo_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    created = await seed_demo_workspace(
        db=db,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )
    return {"message": "Demo data seeded.", "created": created}
