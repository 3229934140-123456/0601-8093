from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BudgetBase(BaseModel):
    category_id: int
    amount: float = Field(..., gt=0)
    year: int
    month: int = Field(..., ge=1, le=12)
    description: Optional[str] = None


class BudgetCreate(BudgetBase):
    pass


class BudgetUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    description: Optional[str] = None


class BudgetOut(BudgetBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BudgetWithSpent(BudgetOut):
    spent_amount: float = 0.0
    remaining_amount: float = 0.0
    is_over_budget: bool = False
    spent_percentage: float = 0.0
