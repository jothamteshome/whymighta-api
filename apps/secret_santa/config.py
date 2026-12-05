from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class SecretSantaConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SECRET_SANTA_",
        extra="ignore"
    )

    ADMIN_KEY: SecretStr = Field(min_length=32) 
    JOIN_CODE: SecretStr = Field(min_length=8)
    STATE_KEY: SecretStr