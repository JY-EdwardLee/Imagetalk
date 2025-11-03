from fastapi import FastAPI
from api.user import router as user_router
from api.friend import router as friend_router
from api.schedule import router as schedule_router
from api.project import router as project_router
from api.message import router as message_router
from api.media import router as media_router
app = FastAPI()

prefix = "/api"
app.include_router(user_router, prefix=prefix)
app.include_router(friend_router, prefix=prefix)
app.include_router(schedule_router, prefix=prefix)
app.include_router(project_router, prefix=prefix)
app.include_router(message_router, prefix=prefix)
app.include_router(media_router, prefix=prefix)

@app.get("/")
def health_check_handler():
    return {"status": "ok"}