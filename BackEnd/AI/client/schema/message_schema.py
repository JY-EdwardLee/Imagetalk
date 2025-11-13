from pydantic import BaseModel, Field
from typing import List, Optional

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

class TranslateRequest(BaseModel):
    text: str = Field(description="messages")
    source: str = Field(description="source language")
    target: str = Field(description="target language")
    message_id: Optional[int] = Field(default=None, description="message id")

class TranslateResponse(BaseModel):
    text: str = Field(description="messages")
    message: str = Field(description="response message")
    source: str = Field(description="source language")
    target: str = Field(description="target language")
    message_id: Optional[int] = Field(default=None, description="message id")

class BatchTranslateRequest(BaseModel):
    texts: List[str] = Field(description="list of texts to translate")
    source: str = Field(description="source language")
    target: str = Field(description="target language")
    message_ids: Optional[List[int]] = Field(default=None, description="list of message ids")

class BatchTranslateResponse(BaseModel):
    messages: List[str] = Field(description="list of translated messages")
    source: str = Field(description="source language")
    target: str = Field(description="target language")
    message_ids: Optional[List[int]] = Field(default=None, description="list of message ids")
