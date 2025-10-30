from pydantic_settings import BaseSettings
from pydantic import SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
    )

    OPENAI_API_KEY: str

settings = Settings()
