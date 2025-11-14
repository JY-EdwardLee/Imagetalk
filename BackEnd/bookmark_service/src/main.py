import asyncio
from contextlib import asynccontextmanager
from http.client import HTTPException
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from kafka import consume_messages
from model import Bookmark
from repository import BookmarkRepository
from request import BookmarkCreateRequest
from response import BookmarkResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    kafka_task = asyncio.create_task(consume_messages())
    print("✅ Kafka Consumer started.")

    yield  # 여기까지가 startup

    # shutdown
    kafka_task.cancel()
    try:
        await kafka_task
    except asyncio.CancelledError:
        print("🛑 Kafka consumer stopped.")

app = FastAPI(root_path="/api/bookmarks")

@app.get("/health")
def health_check_handler():
    return {"ping": "pong"}


@app.post("/", status_code=201)
async def create_bookmark_handler(
    request: BookmarkCreateRequest,
    bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
) -> BookmarkResponse:

    bookmark = await bookmark_repo.create_bookmark(Bookmark.create(request))
    if not bookmark:
        raise HTTPException(status_code=409, detail="Bookmark Already Exists")

    return BookmarkResponse.model_validate(bookmark)


@app.delete("/{bookmark_id}", status_code=204)
async def delete_bookmark_handler(
        bookmark_id: int,
        bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
):
    await bookmark_repo.delete_bookmark_by_bookmark_id(bookmark_id=bookmark_id)




# CORS 설정 (HttpOnly Cookie 사용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,  # Cookie 전송 허용 
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Set-Cookie"]  # Cookie 헤더 노출
)


