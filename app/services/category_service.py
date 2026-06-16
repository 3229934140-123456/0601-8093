from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.category import Category, CategoryType
from app.repositories.category_repo import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryWithChildren


class CategoryService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CategoryRepository(db)

    def create_category(self, data: CategoryCreate) -> Category:
        if data.parent_id is not None:
            parent = self.repo.get_by_id(data.parent_id)
            if not parent:
                raise HTTPException(status_code=404, detail="父分类不存在")
            if parent.type != data.type:
                raise HTTPException(
                    status_code=400,
                    detail="子分类类型必须与父分类一致",
                )
        category = self.repo.create(data)
        self.db.commit()
        self.db.refresh(category)
        return category

    def get_category(self, category_id: int) -> Category:
        category = self.repo.get_by_id(category_id)
        if not category:
            raise HTTPException(status_code=404, detail="分类不存在")
        return category

    def list_categories(self, category_type: Optional[CategoryType] = None) -> List[Category]:
        if category_type:
            return self.repo.list_by_type(category_type)
        return self.repo.list_all()

    def list_category_tree(self, category_type: Optional[CategoryType] = None) -> List[CategoryWithChildren]:
        roots = self.repo.list_root_categories(category_type)
        return [self._build_tree(root) for root in roots]

    def _build_tree(self, category: Category) -> CategoryWithChildren:
        children = self.repo.list_children(category.id)
        result = CategoryWithChildren.model_validate(category)
        result.children = [self._build_tree(child) for child in children]
        return result

    def update_category(self, category_id: int, data: CategoryUpdate) -> Category:
        category = self.get_category(category_id)
        category = self.repo.update(category, data)
        self.db.commit()
        self.db.refresh(category)
        return category

    def delete_category(self, category_id: int) -> None:
        category = self.get_category(category_id)
        children = self.repo.list_children(category_id)
        if children:
            raise HTTPException(
                status_code=400,
                detail="存在子分类，无法删除，请先删除子分类",
            )
        self.repo.delete(category)
        self.db.commit()
