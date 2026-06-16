from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.monthly_stats import MonthlyStats


class MonthlyStatsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(
        self,
        year: int,
        month: int,
        category_id: Optional[int] = None,
        account_id: Optional[int] = None,
    ) -> Optional[MonthlyStats]:
        query = self.db.query(MonthlyStats).filter(
            MonthlyStats.year == year,
            MonthlyStats.month == month,
        )
        if category_id is not None:
            query = query.filter(MonthlyStats.category_id == category_id)
        else:
            query = query.filter(MonthlyStats.category_id.is_(None))
        if account_id is not None:
            query = query.filter(MonthlyStats.account_id == account_id)
        else:
            query = query.filter(MonthlyStats.account_id.is_(None))
        return query.first()

    def create_or_update(
        self,
        year: int,
        month: int,
        category_id: Optional[int],
        account_id: Optional[int],
        income_delta: float = 0.0,
        expense_delta: float = 0.0,
        transfer_out_delta: float = 0.0,
        transfer_in_delta: float = 0.0,
        count_delta: int = 0,
    ) -> MonthlyStats:
        stats = self.get(year, month, category_id, account_id)
        if stats is None:
            stats = MonthlyStats(
                year=year,
                month=month,
                category_id=category_id,
                account_id=account_id,
                income_total=max(0.0, income_delta),
                expense_total=max(0.0, expense_delta),
                transfer_out_total=max(0.0, transfer_out_delta),
                transfer_in_total=max(0.0, transfer_in_delta),
                transaction_count=max(0, count_delta),
            )
            self.db.add(stats)
        else:
            stats.income_total = max(0.0, stats.income_total + income_delta)
            stats.expense_total = max(0.0, stats.expense_total + expense_delta)
            stats.transfer_out_total = max(0.0, stats.transfer_out_total + transfer_out_delta)
            stats.transfer_in_total = max(0.0, stats.transfer_in_total + transfer_in_delta)
            stats.transaction_count = max(0, stats.transaction_count + count_delta)
        self.db.flush()
        self.db.refresh(stats)
        return stats

    def list_by_month(self, year: int, month: int) -> List[MonthlyStats]:
        return (
            self.db.query(MonthlyStats)
            .filter(MonthlyStats.year == year, MonthlyStats.month == month)
            .all()
        )

    def list_by_month_grouped_by_category(self, year: int, month: int) -> List[MonthlyStats]:
        return (
            self.db.query(MonthlyStats)
            .filter(
                MonthlyStats.year == year,
                MonthlyStats.month == month,
                MonthlyStats.category_id.isnot(None),
                MonthlyStats.account_id.is_(None),
            )
            .all()
        )

    def list_by_month_grouped_by_account(self, year: int, month: int) -> List[MonthlyStats]:
        return (
            self.db.query(MonthlyStats)
            .filter(
                MonthlyStats.year == year,
                MonthlyStats.month == month,
                MonthlyStats.category_id.is_(None),
                MonthlyStats.account_id.isnot(None),
            )
            .all()
        )

    def get_overall_by_month(self, year: int, month: int) -> Optional[MonthlyStats]:
        return (
            self.db.query(MonthlyStats)
            .filter(
                MonthlyStats.year == year,
                MonthlyStats.month == month,
                MonthlyStats.category_id.is_(None),
                MonthlyStats.account_id.is_(None),
            )
            .first()
        )

    def list_trend(self, start_year: int, start_month: int, end_year: int, end_month: int) -> List[MonthlyStats]:
        results = []
        y, m = start_year, start_month
        while (y, m) <= (end_year, end_month):
            stats = self.get_overall_by_month(y, m)
            if stats:
                results.append(stats)
            else:
                empty = MonthlyStats(
                    year=y,
                    month=m,
                    category_id=None,
                    account_id=None,
                    income_total=0.0,
                    expense_total=0.0,
                    transfer_out_total=0.0,
                    transfer_in_total=0.0,
                    transaction_count=0,
                )
                results.append(empty)
            m += 1
            if m > 12:
                m = 1
                y += 1
        return results
