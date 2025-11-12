from datetime import datetime
from pydantic import BaseModel, ConfigDict

class BookmarkResponse(BaseModel):
    bookmark_id : int
    user_id : int
    media_id : int
    created_at : datetime

    model_config = ConfigDict(from_attributes=True)

