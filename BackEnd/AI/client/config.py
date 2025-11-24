from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
        extra="ignore"
    )

    DEBUG: bool = False
    GMS_API_KEY: str
    ANTHROPIC_API_URL: str

    PAPAGO_API_URL: str = "https://papago.apigw.ntruss.com/nmt/v1"
    PAPAGO_SECRET_KEY: str = ""
    PAPAGO_CLIENT_ID: str = ""

settings = Settings()
