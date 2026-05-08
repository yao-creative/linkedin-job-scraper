from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LinkedIn Job Search API"
    database_url: str = "sqlite:///./linkedin_jobs.db"
    workflow_backend: str = "inline"
    alert_email_from: str = "alerts@example.com"
    alert_email_to: str = "operator@example.com"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
