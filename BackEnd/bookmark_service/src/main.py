from http.client import HTTPException
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from model import Bookmark
from repository import BookmarkRepository
from request import BookmarkCreateRequest
from response import BookmarkResponse

app = FastAPI(root_path="/api/bookmarks")

@app.get("/health")
def health_check_handler():
    return {"ping": "pong"}



@app.post("", status_code=201)
def create_bookmark_handler(
    request: BookmarkCreateRequest,
    bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
) -> BookmarkResponse:
    user = bookmark_repo.get_user_by_user_id(request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User Not Found")

    media = bookmark_repo.get_media_by_media_id(request.media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media Not Found")

    bookmark = bookmark_repo.create_bookmark(Bookmark.create(request))
    if not bookmark:
        raise HTTPException(status_code=409, detail="Bookmark Already Exists")

    return BookmarkResponse.model_validate(bookmark)


@app.delete("/{bookmark_id}", status_code=204)
def delete_bookmark_handler(
        bookmark_id: int,
        bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
):
    bookmark_repo.delete_bookmark_by_bookmark_id(bookmark_id=bookmark_id)

# CORS 설정 (HttpOnly Cookie 사용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,  # Cookie 전송 허용 
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Set-Cookie"]  # Cookie 헤더 노출
)