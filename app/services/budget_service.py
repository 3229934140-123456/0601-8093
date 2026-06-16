from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import CategoryType
from app.repositories.budget_repo import BudgetRepository
from app.repositories.category_repo import CategoryRepository
from app.repositories.stats_repo import MonthlyStatsRepository
from app.schemas.budget import BudgetCreate, BudgetUpdate, BudgetWithSpent


class BudgetService:
    def __init__(self, db: Session):
        self.db = db
        self.budget_repo = BudgetRepository(db)
        self.category_repo = CategoryRepository(db)
        self.stats_repo = MonthlyStatsRepository(db)

    def _validate_budget(self, category_id: int, year: int, month: int) -> None:
        category = self.category_repo.get_by_id(category_id)
        if not category:
            raise HTTPException(status_code=404, detail="分类不存在")
        if category.type != CategoryType.EXPENSE:
            raise HTTPException(status_code=400, detail="只能为支出分类设置预算")

        existing = self.budget_repo.get_by_category_and_month(category_id, year, month)
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"该分类 {year}年{month}月 已存在预算",
            )

    def create_budget(self, data: BudgetCreate) -> Budget:
        self._validate_budget(data.category_id, data.year, data.month)
        budget = self.budget_repo.create(data)
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def get_budget(self, budget_id: int) -> Budget:
        budget = self.budget_repo.get_by_id(budget_id)
        if not budget:
            raise HTTPException(status_code=404, detail="预算不存在")
        return budget

    def _enrich_with_spent(self, budget: Budget) -> BudgetWithSpent:
        stats = self.stats_repo.get(
            year=budget.year,
            month=budget.month,
            category_id=budget.category_id,
            account_id=None,
        )
        spent_amount = stats.expense_total if stats else 0.0
        remaining = budget.amount - spent_amount
        is_over = remaining < 0
        percentage = (spent_amount / budget.amount * 100) if budget.amount > 0 else 0

        result = BudgetWithSpent.model_validate(budget)
        result.spent_amount = spent_amount
        result.remaining_amount = remaining
        result.is_over_budget = is_over
        result.spent_percentage = percentage
        return result

    def get_budget_with_spent(self, budget_id: int) -> BudgetWithSpent:
        budget = self.get_budget(budget_id)
        return self._enrich_with_spent(budget)

    def list_budgets(self, year: Optional[int] = None, month: Optional[int] = None) -> List[BudgetWithSpent]:
        if year and month:
            budgets = self.budget_repo.list_by_month(year, month)
        else:
            budgets = self.budget_repo.list_all()
        return [self._enrich_with_spent(b) for b in budgets]

    def get_over_budget_alerts(self, year: int, month: int) -> List[BudgetWithSpent]:
        budgets = self.budget_repo.list_by_month(year, month)
        enriched = [self._enrich_with_spent(b) for b in budgets]
        return [b for b in enriched if b.is_over_budget or b.spent_percentage >= 80]

    def update_budget(self, budget_id: int, data: BudgetUpdate) -> Budget:
        budget = self.get_budget(budget_id)
        budget = self.budget_repo.update(budget, data)
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def delete_budget(self, budget_id: int) -> None:
        budget = self.get_budget(budget_id)
        self.budget_repo.delete(budget)
        self.db.commit()
