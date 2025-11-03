from fastapi import FastAPI
from api.user import router as user_router

app = FastAPI()

app.include_router(user_router)


@app.get("/")
def health_check_handler():
    return {"status": "ok"}