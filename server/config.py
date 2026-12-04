from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

class ServerConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    ENV: Literal["development", "production"] = "development"

    CORS_ORIGINS: str = ""

    DATA_DIR: Path = Path("data")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENV == "production"