from fastapi import FastAPI
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    MY_ENV_VALUE: str

    class Config:
        env_file = ".env"  # 로컬 개발용, Swarm에서는 주입된 env가 자동 적용됨

settings = Settings()
app = FastAPI()

@app.get("/")
def read_root():
    return {
        "message": "Hello2 FastAPI, 리팩토링 및 빌드 유발3",
        "env_value": settings.MY_ENV_VALUE
    }
