from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.schemas.budget import BudgetCreate, BudgetUpdate


class BudgetRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: BudgetCreate) -> Budget:
        budget = Budget(
            category_id=data.category_id,
            amount=data.amount,
            year=data.year,
            month=data.month,
            description=data.description,
        )
        self.db.add(budget)
        self.db.flush()
        return budget

    def get_by_id(self, budget_id: int) -> Optional[Budget]:
        return self.db.query(Budget).filter(Budget.id == budget_id).first()

    def get_by_category_and_month(self, category_id: int, year: int, month: int) -> Optional[Budget]:
        return (
            self.db.query(Budget)
            .filter(
                Budget.category_id == category_id,
                Budget.year == year,
                Budget.month == month,
            )
            .first()
        )

    def list_by_month(self, year: int, month: int) -> List[Budget]:
        return (
            self.db.query(Budget)
            .filter(Budget.year == year, Budget.month == month)
            .order_by(Budget.amount.desc())
            .all()
        )

    def list_all(self) -> List[Budget]:
        return self.db.query(Budget).order_by(Budget.year.desc(), Budget.month.desc()).all()

    def update(self, budget: Budget, data: BudgetUpdate) -> Budget:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(budget, key, value)
        self.db.flush()
        return budget

    def delete(self, budget: Budget) -> None:
        self.db.delete(budget)
        self.db.flush()
