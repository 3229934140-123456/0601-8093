from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.category import Category, CategoryType
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: CategoryCreate) -> Category:
        category = Category(
            name=data.name,
            type=data.type,
            parent_id=data.parent_id,
            icon=data.icon,
        )
        self.db.add(category)
        self.db.flush()
        return category

    def get_by_id(self, category_id: int) -> Optional[Category]:
        return self.db.query(Category).filter(Category.id == category_id).first()

    def list_all(self) -> List[Category]:
        return self.db.query(Category).order_by(Category.type, Category.name).all()

    def list_by_type(self, category_type: CategoryType) -> List[Category]:
        return (
            self.db.query(Category)
            .filter(Category.type == category_type)
            .order_by(Category.name)
            .all()
        )

    def list_root_categories(self, category_type: Optional[CategoryType] = None) -> List[Category]:
        query = self.db.query(Category).filter(Category.parent_id.is_(None))
        if category_type:
            query = query.filter(Category.type == category_type)
        return query.order_by(Category.name).all()

    def list_children(self, parent_id: int) -> List[Category]:
        return (
            self.db.query(Category)
            .filter(Category.parent_id == parent_id)
            .order_by(Category.name)
            .all()
        )

    def update(self, category: Category, data: CategoryUpdate) -> Category:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(category, key, value)
        self.db.flush()
        return category

    def delete(self, category: Category) -> None:
        self.db.delete(category)
        self.db.flush()
