from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.accounts import router as accounts_router
from app.api.categories import router as categories_router
from app.api.transactions import router as transactions_router
from app.api.budgets import router as budgets_router
from app.api.stats import router as stats_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description="个人记账应用后端 API - 支持多账户、收支记录、分类、预算与统计报表",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def startup():
        init_db()

    @app.get("/", tags=["系统"])
    def root():
        return {
            "app": settings.app_name,
            "version": "1.0.0",
            "docs": "/docs",
        }

    @app.get("/health", tags=["系统"])
    def health_check():
        return {"status": "ok"}

    app.include_router(accounts_router)
    app.include_router(categories_router)
    app.include_router(transactions_router)
    app.include_router(budgets_router)
    app.include_router(stats_router)

    return app


app = create_app()
