
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = Field(min_length=1)
    JWT_SECRET_KEY: str = ""
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, gt=0, le=1440)
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, gt=0, le=365)
    JWT_REFRESH_COOKIE_SECURE: bool = True
    JWT_ISSUER: str = "saitynai"
    IMAGE_STORAGE_DIR: Path = Field(
        default=Path("./data/images"),
        validation_alias=AliasChoices("IMAGE_STORAGE_DIR", "UPLOADED_IMAGE_URL"),
    )
    FRONTEND_DIST_DIR: Path = Path("./frontend-src/dist")


settings = Settings()
