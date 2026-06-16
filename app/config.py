from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "个人记账应用"
    database_url: str = "sqlite:///./accounting.db"
    debug: bool = False

    class Config:
        env_file = ".env"


settings = Settings()
