from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.budget import BudgetCreate, BudgetUpdate, BudgetOut, BudgetWithSpent
from app.services.budget_service import BudgetService

router = APIRouter(prefix="/api/budgets", tags=["预算管理"])


@router.post("", response_model=BudgetOut, summary="创建预算")
def create_budget(data: BudgetCreate, db: Session = Depends(get_db)):
    service = BudgetService(db)
    return service.create_budget(data)


@router.get("", response_model=List[BudgetWithSpent], summary="获取预算列表")
def list_budgets(
    year: Optional[int] = None,
    month: Optional[int] = Query(None, ge=1, le=12),
    db: Session = Depends(get_db),
):
    service = BudgetService(db)
    return service.list_budgets(year, month)


@router.get("/alerts", response_model=List[BudgetWithSpent], summary="获取预算超支/临近提醒")
def get_budget_alerts(
    year: int,
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
):
    service = BudgetService(db)
    return service.get_over_budget_alerts(year, month)


@router.get("/{budget_id}", response_model=BudgetWithSpent, summary="获取预算详情（含已用金额）")
def get_budget(budget_id: int, db: Session = Depends(get_db)):
    service = BudgetService(db)
    return service.get_budget_with_spent(budget_id)


@router.put("/{budget_id}", response_model=BudgetOut, summary="更新预算")
def update_budget(
    budget_id: int,
    data: BudgetUpdate,
    db: Session = Depends(get_db),
):
    service = BudgetService(db)
    return service.update_budget(budget_id, data)


@router.delete("/{budget_id}", summary="删除预算")
def delete_budget(budget_id: int, db: Session = Depends(get_db)):
    service = BudgetService(db)
    service.delete_budget(budget_id)
    return {"message": "删除成功"}
