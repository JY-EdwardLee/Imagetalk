from fastapi import Form
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from uuid import UUID

# Produce Message Schema (Kafka로 전송할 메시지)
class ProduceMessage(BaseModel):
    file_id : UUID = Field(description="file id")
    project_id : int = Field(description="project id")
    message_id : Optional[int] = Field(description="message id")
    uploader_id : int = Field(description="uploader id")
    tag : Optional[str] = Field(description="tag")
    file_name : str = Field(description="media type")
    file_url : Optional[str] = Field(default=None, description="media url")
    version : Optional[int] = Field(default=1, description="media version")
    file_created_at : Optional[datetime] = Field(default=None, description="media created at")
    file_updated_at : Optional[datetime] = Field(default=None, description="media updated at")

# request Schema (메타데이터만)
class RequestMessage(BaseModel):
    project_id : int
    message_id : Optional[int]
    uploader_id : int
    tag : Optional[str]

    @classmethod
    def as_form(
        cls,
        project_id: int = Form(..., description="project id"),
        message_id: Optional[int] = Form(default=None, description="message id"),
        uploader_id: int = Form(..., description="uploader id"),
        tag: Optional[str] = Form(default=None, description="tag")
    ):
        return cls(
            project_id=project_id,
            message_id=message_id,
            uploader_id=uploader_id,
            tag=tag,
        )

# response Schema
class ResponseMessage(BaseModel):
    message : str = Field(description="response message")
    file_id : Optional[str] = Field(default=None, description="file id (UUID as string)")
    file_url : Optional[str] = Field(default=None, description="file url")
    file_name : Optional[str] = Field(default=None, description="file name")