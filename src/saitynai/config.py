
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
    IMAGE_STORAGE_DIR: Path = Field(
        default=Path("./data/images"),
        validation_alias=AliasChoices("IMAGE_STORAGE_DIR", "UPLOADED_IMAGE_URL"),
    )


settings = Settings()
