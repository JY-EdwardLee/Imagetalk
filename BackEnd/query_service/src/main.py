from fastapi import FastAPI
from api.user import router as user_router
from api.friend import router as friend_router

app = FastAPI()

prefix = "/api"
app.include_router(user_router, prefix=prefix)
app.include_router(friend_router, prefix=prefix)



@app.get("/")
def health_check_handler():
    return {"status": "ok"}