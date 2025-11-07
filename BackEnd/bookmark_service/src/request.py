from pydantic import BaseModel

class BookmarkCreateRequest(BaseModel):
    user_id: int
    media_id: int