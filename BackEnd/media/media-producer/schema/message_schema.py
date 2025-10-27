from fastapi import Form, File, UploadFile
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import uuid

# Produce Message Schema (Kafka로 전송할 메시지)
class ProduceMessage(BaseModel):
    file_id : uuid.uuid4 = Field(description="file id")
    project_id : int = Field(description="project id")
    message_id : int = Field(description="message id")
    uploader_id : int = Field(description="uploader id")
    file_name : str = Field(description="media type")
    file_url : Optional[str] = Field(default=None, description="media url")
    version : Optional[int] = Field(default=1, description="media version")
    file_created_at : Optional[datetime] = Field(default=None, description="media created at")
    file_updated_at : Optional[datetime] = Field(default=None, description="media updated at")

# request Schema (메타데이터만)
class RequestMessage(BaseModel):
    media_file : UploadFile = File(..., description="media file")
    project_id : int = Form(description="project id")
    message_id : int = Form(description="message id")
    uploader_id : int = Form(description="uploader id")
    tag : str = Form(description="media type")

# response Schema
class ResponseMessage(BaseModel):
    message : str = Field(description="response message")