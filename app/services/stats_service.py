from typing import List

from sqlalchemy.orm import Session

from app.repositories.stats_repo import MonthlyStatsRepository
from app.repositories.account_repo import AccountRepository
from app.repositories.category_repo import CategoryRepository
from app.schemas.stats import (
    MonthlySummary,
    MonthlyCategoryStats,
    MonthlyAccountStats,
    TrendReport,
    TrendItem,
)


class StatsService:
    def __init__(self, db: Session):
        self.db = db
        self.stats_repo = MonthlyStatsRepository(db)
        self.account_repo = AccountRepository(db)
        self.category_repo = CategoryRepository(db)

    def get_monthly_summary(self, year: int, month: int) -> MonthlySummary:
        overall = self.stats_repo.get_overall_by_month(year, month)
        by_category_stats = self.stats_repo.list_by_month_grouped_by_category(year, month)
        by_account_stats = self.stats_repo.list_by_month_grouped_by_account(year, month)

        total_income = overall.income_total if overall else 0.0
        total_expense = overall.expense_total if overall else 0.0
        total_transfer_in = overall.transfer_in_total if overall else 0.0
        total_transfer_out = overall.transfer_out_total if overall else 0.0
        tx_count = overall.transaction_count if overall else 0

        by_category: List[MonthlyCategoryStats] = []
        for s in by_category_stats:
            category = self.category_repo.get_by_id(s.category_id) if s.category_id else None
            by_category.append(
                MonthlyCategoryStats(
                    category_id=s.category_id,
                    category_name=category.name if category else "未分类",
                    income_total=s.income_total,
                    expense_total=s.expense_total,
                    net_total=s.income_total - s.expense_total,
                    transaction_count=s.transaction_count,
                )
            )
        by_category.sort(key=lambda x: x.expense_total, reverse=True)

        by_account: List[MonthlyAccountStats] = []
        for s in by_account_stats:
            account = self.account_repo.get_by_id(s.account_id) if s.account_id else None
            by_account.append(
                MonthlyAccountStats(
                    account_id=s.account_id,
                    account_name=account.name if account else "未知账户",
                    income_total=s.income_total,
                    expense_total=s.expense_total,
                    transfer_in_total=s.transfer_in_total,
                    transfer_out_total=s.transfer_out_total,
                    net_total=s.income_total - s.expense_total + s.transfer_in_total - s.transfer_out_total,
                    transaction_count=s.transaction_count,
                )
            )

        return MonthlySummary(
            year=year,
            month=month,
            total_income=total_income,
            total_expense=total_expense,
            net_balance=total_income - total_expense,
            total_transfer_in=total_transfer_in,
            total_transfer_out=total_transfer_out,
            transaction_count=tx_count,
            by_category=by_category,
            by_account=by_account,
        )

    def get_trend_report(self, start_year: int, start_month: int, end_year: int, end_month: int) -> TrendReport:
        stats_list = self.stats_repo.list_trend(start_year, start_month, end_year, end_month)

        items: List[TrendItem] = []
        for s in stats_list:
            items.append(
                TrendItem(
                    year=s.year,
                    month=s.month,
                    total_income=s.income_total,
                    total_expense=s.expense_total,
                    net_balance=s.income_total - s.expense_total,
                )
            )

        return TrendReport(
            start_year=start_year,
            start_month=start_month,
            end_year=end_year,
            end_month=end_month,
            items=items,
        )
