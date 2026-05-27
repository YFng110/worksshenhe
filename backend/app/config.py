"""应用配置，全部从环境变量读取，提供合理的本地开发默认值。"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/moderation"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "dev-secret-change-in-production"
    access_token_expire_minutes: int = 480
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50

    # Worker 配置
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
