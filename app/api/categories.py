from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.category import CategoryType
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryOut, CategoryWithChildren
from app.services.category_service import CategoryService

router = APIRouter(prefix="/api/categories", tags=["分类管理"])


@router.post("", response_model=CategoryOut, summary="创建分类")
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    service = CategoryService(db)
    return service.create_category(data)


@router.get("", response_model=List[CategoryOut], summary="获取分类列表")
def list_categories(
    type: Optional[CategoryType] = None,
    db: Session = Depends(get_db),
):
    service = CategoryService(db)
    return service.list_categories(type)


@router.get("/tree", response_model=List[CategoryWithChildren], summary="获取分类树形结构")
def list_category_tree(
    type: Optional[CategoryType] = None,
    db: Session = Depends(get_db),
):
    service = CategoryService(db)
    return service.list_category_tree(type)


@router.get("/{category_id}", response_model=CategoryOut, summary="获取分类详情")
def get_category(category_id: int, db: Session = Depends(get_db)):
    service = CategoryService(db)
    return service.get_category(category_id)


@router.put("/{category_id}", response_model=CategoryOut, summary="更新分类")
def update_category(
    category_id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
):
    service = CategoryService(db)
    return service.update_category(category_id, data)


@router.delete("/{category_id}", summary="删除分类")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    service = CategoryService(db)
    service.delete_category(category_id)
    return {"message": "删除成功"}
