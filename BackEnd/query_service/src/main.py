from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.user import router as user_router
from api.friend import router as friend_router
from api.schedule import router as schedule_router
from api.project import router as project_router
from api.message import router as message_router
from api.media import router as media_router
from api.canvas import router as canvas_router

app = FastAPI(root_path="/api/query")

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://localhost:5173",
        "http://70.12.247.33:5173", 
        "https://70.12.247.33:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Set-Cookie"]
)
app.include_router(user_router)
app.include_router(friend_router)
app.include_router(schedule_router)
app.include_router(project_router)
app.include_router(message_router)
app.include_router(media_router)
app.include_router(canvas_router)

@app.get("/")
def health_check_handler():
    return {"status": "ok"}