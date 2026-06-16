from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.stats import MonthlySummary, TrendReport
from app.services.stats_service import StatsService

router = APIRouter(prefix="/api/stats", tags=["统计报表"])


@router.get("/monthly", response_model=MonthlySummary, summary="获取月度统计汇总")
def get_monthly_summary(
    year: int,
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
):
    service = StatsService(db)
    return service.get_monthly_summary(year, month)


@router.get("/trend", response_model=TrendReport, summary="获取月度趋势报告")
def get_trend_report(
    start_year: int,
    start_month: int = Query(..., ge=1, le=12),
    end_year: int = None,
    end_month: int = Query(None, ge=1, le=12),
    db: Session = Depends(get_db),
):
    if end_year is None:
        end_year = start_year
    if end_month is None:
        end_month = start_month
    service = StatsService(db)
    return service.get_trend_report(start_year, start_month, end_year, end_month)
