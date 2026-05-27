"""统计 API 路由。"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user
from app.models.file import File
from app.schemas.stats import OverviewStats, DailyStats, TrendStats

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview", response_model=OverviewStats)
async def overview(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """今日审核概览。"""
    today = datetime.now(timezone.utc).date()
    query = select(
        func.count(File.id).label("total"),
        func.sum(func.case((File.status == "passed", 1), else_=0)).label("passed"),
        func.sum(func.case((File.status == "flagged", 1), else_=0)).label("flagged"),
        func.sum(func.case((File.status == "rejected", 1), else_=0)).label("rejected"),
        func.sum(func.case((File.status.in_(["pending", "processing"]), 1), else_=0)).label("pending"),
    ).where(cast(File.created_at, Date) == today)

    result = await db.execute(query)
    row = result.one()
    return OverviewStats(
        today_total=row.total or 0,
        passed=row.passed or 0,
        flagged=row.flagged or 0,
        rejected=row.rejected or 0,
        pending=row.pending or 0,
    )


@router.get("/trends", response_model=TrendStats)
async def trends(
    days: int = Query(7, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """最近 N 天每日统计趋势。"""
    start_date = datetime.now(timezone.utc).date() - timedelta(days=days - 1)
    query = (
        select(
            cast(File.created_at, Date).label("date"),
            func.count(File.id).label("total"),
            func.sum(func.case((File.status == "passed", 1), else_=0)).label("passed"),
            func.sum(func.case((File.status == "flagged", 1), else_=0)).label("flagged"),
            func.sum(func.case((File.status == "rejected", 1), else_=0)).label("rejected"),
        )
        .where(cast(File.created_at, Date) >= start_date)
        .group_by(cast(File.created_at, Date))
        .order_by(cast(File.created_at, Date))
    )
    result = await db.execute(query)
    rows = result.all()

    return TrendStats(
        days=[
            DailyStats(
                date=str(row.date),
                total=row.total,
                passed=row.passed or 0,
                flagged=row.flagged or 0,
                rejected=row.rejected or 0,
            )
            for row in rows
        ]
    )
