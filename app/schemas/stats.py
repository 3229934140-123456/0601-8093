from typing import Optional, List, Dict, Any
from datetime import datetime

from pydantic import BaseModel


class MonthlyCategoryStats(BaseModel):
    category_id: Optional[int]
    category_name: Optional[str]
    income_total: float
    expense_total: float
    net_total: float
    transaction_count: int


class MonthlyAccountStats(BaseModel):
    account_id: Optional[int]
    account_name: Optional[str]
    income_total: float
    expense_total: float
    transfer_in_total: float
    transfer_out_total: float
    net_total: float
    transaction_count: int


class MonthlySummary(BaseModel):
    year: int
    month: int
    total_income: float
    total_expense: float
    net_balance: float
    total_transfer_in: float
    total_transfer_out: float
    transaction_count: int
    by_category: List[MonthlyCategoryStats]
    by_account: List[MonthlyAccountStats]


class TrendItem(BaseModel):
    year: int
    month: int
    total_income: float
    total_expense: float
    net_balance: float


class TrendReport(BaseModel):
    start_year: int
    start_month: int
    end_year: int
    end_month: int
    items: List[TrendItem]


class BudgetAlert(BaseModel):
    category_id: int
    category_name: str
    budget_amount: float
    spent_amount: float
    remaining_amount: float
    is_over_budget: bool
    spent_percentage: float
    message: str
