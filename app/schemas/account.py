from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field

from app.models.account import AccountType


class AccountBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: AccountType
    currency: str = "CNY"
    credit_limit: Optional[float] = None
    bill_day: Optional[int] = Field(None, ge=1, le=31)
    description: Optional[str] = None


class AccountCreate(AccountBase):
    initial_balance: float = 0.0


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    currency: Optional[str] = None
    credit_limit: Optional[float] = None
    bill_day: Optional[int] = None
    description: Optional[str] = None


class AccountOut(AccountBase):
    id: int
    balance: float
    available_balance: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
