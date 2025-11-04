from pydantic import BaseModel, Field
from typing import List

class Dialogue(BaseModel):
    sender_id: int = Field(description="role")
    content: str = Field(description="content")
    created_at: str = Field(description="created at")

class RequestMessage(BaseModel):
    project_id: int = Field(description="project id")
    user_id: int = Field(description="uploader id")
    dialogue: List[Dialogue] = Field(description="messages")    

class ResponseMessage(BaseModel):
    message: str = Field(description="response message")

